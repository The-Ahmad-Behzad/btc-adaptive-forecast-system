# backend/api/forecast.py
import numpy as np
from flask import request
from flask_restful import Resource
from datetime import datetime, timedelta
from backend.api.db import get_db

from backend.models.moving_average import MovingAverageModel
from backend.models.arima_model import ARIMAModel
from backend.models.ensemble import combine_predictions

try:
    from backend.models.gru_model import GRUForecaster
    use_gru = True
except ImportError:
    GRUForecaster = None
    use_gru = False

# Import optional modules for adaptive learning and model versioning
try:
    from backend.models.adaptive_ensemble import AdaptiveEnsemble
    use_adaptive_ensemble = True
except ImportError:
    AdaptiveEnsemble = None
    use_adaptive_ensemble = False

try:
    from backend.models.model_manager import ModelManager
    use_model_manager = True
except ImportError:
    ModelManager = None
    use_model_manager = False


class Forecast(Resource):
    def post(self):
        """POST /api/forecast  { "horizon": 24 }"""
        req = request.get_json(force=True)
        horizon = int(req.get("horizon", 24))

        db = get_db()
        coll_hist = db.get_collection("btc_historical")

        print("\n=== DEBUG: Fetching historical data from MongoDB ===")
        # Use capital letter field names (Date, Close) as stored by ingestion
        data = list(
            coll_hist.find({}, {"_id": 0, "Date": 1, "Close": 1})
            .sort("Date", -1)
            .limit(100)
        )

        total_docs = len(data)
        print(f"DEBUG fetched {total_docs} records from btc_historical")

        if total_docs == 0:
            print("DEBUG: No data found — aborting forecast")
            return {"error": "No historical data available"}, 400

        # --- Extract numeric close prices ---
        # Support both capital and lowercase for compatibility
        cleaned = [
            d.get("Close") or d.get("close") for d in data
            if ("Close" in d or "close" in d) and isinstance(d.get("Close") or d.get("close"), (int, float))
        ]

        if not cleaned:
            print("DEBUG: No valid numeric 'Close' data found.")
            return {"error": "No valid numeric 'Close' data in database"}, 400

        # Reverse to chronological order
        series = np.array(cleaned[::-1])
        print(f"DEBUG: Series length = {len(series)}, last 5 closes = {series[-5:]}")

        # --- Determine last historical date ---
        # Use capital letter field name (Date) as stored by ingestion
        last_doc = coll_hist.find_one({}, sort=[("Date", -1)])
        if last_doc:
            # Support both capital and lowercase for compatibility
            last_date = last_doc.get("Date") or last_doc.get("date")
            if last_date:
                if isinstance(last_date, str):
                    try:
                        # Handle both ISO format and YYYY-MM-DD format
                        if "T" in last_date or "Z" in last_date:
                            last_date = datetime.fromisoformat(last_date.replace("Z", "+00:00"))
                        else:
                            # YYYY-MM-DD format
                            last_date = datetime.strptime(last_date, "%Y-%m-%d")
                    except Exception as e:
                        print(f"DEBUG: Could not parse date '{last_date}': {e}")
                        last_date = datetime.utcnow()
                elif isinstance(last_date, datetime):
                    # Already a datetime object
                    pass
                else:
                    last_date = datetime.utcnow()
            else:
                last_date = datetime.utcnow()
        else:
            last_date = datetime.utcnow()

        print(f"DEBUG: Last historical date = {last_date}")

        # --- Generate forecast dates (start after last historical record) ---
        forecast_dates = [
            last_date + timedelta(hours=i + 1) for i in range(horizon)
        ]

        # --- Run models ---
        print("DEBUG: Running Moving Average and ARIMA models...")
        ma_model = MovingAverageModel(window=5).fit(series)
        arima_model = ARIMAModel(order=(2, 1, 2)).fit(series)

        ma_pred = ma_model.predict(horizon)
        arima_pred = arima_model.predict(horizon)
        gru_pred = None
        gru_model = None

        if use_gru:
            print("DEBUG: Running GRU model...")
            try:
                # Use adaptive lookback based on data size, but at least 10
                # For longer series, use more context; for shorter, use less
                adaptive_lookback = min(max(10, len(series) // 10), 60)
                gru_model = GRUForecaster(lookback=adaptive_lookback, epochs=50).fit(series)
                gru_pred = gru_model.predict(horizon)
            except Exception as e:
                print(f"⚠️ WARNING: GRU model failed — {e}")
        else:
            print("DEBUG: GRU model not available, skipping.")

        # --- Combine predictions with adaptive ensemble if available ---
        adaptive_ensemble = None
        if use_adaptive_ensemble and AdaptiveEnsemble is not None:
            try:
                adaptive_ensemble = AdaptiveEnsemble()
                ensemble_pred = adaptive_ensemble.combine_predictions({
                    "moving_average": ma_pred,
                    "arima": arima_pred,
                    "gru": gru_pred
                } if gru_pred is not None else {
                    "moving_average": ma_pred,
                    "arima": arima_pred
                })
            except Exception as e:
                print(f"⚠️  Adaptive ensemble failed, using simple average: {e}")
                ensemble_pred = combine_predictions(ma_pred, arima_pred, gru_pred)
        else:
            print("DEBUG: Adaptive ensemble not available, using simple average")
            ensemble_pred = combine_predictions(ma_pred, arima_pred, gru_pred)

        # --- Evaluate (optional metrics) ---
        metrics = {"ma": {}, "arima": {}, "gru": {}, "ensemble": {}}
        if len(series) > horizon:
            true = series[-horizon:]
            metrics["ma"] = ma_model.evaluate(true, ma_pred)
            metrics["arima"] = arima_model.evaluate(true, arima_pred)
            if gru_pred is not None:
                metrics["gru"] = gru_model.evaluate(true, gru_pred)
            metrics["ensemble"] = ma_model.evaluate(true, ensemble_pred)

        # --- Save model versions if versioning is enabled ---
        model_versions = {}
        
        if use_model_manager and ModelManager is not None:
            try:
                model_manager = ModelManager()
                # Save MA model version
                ma_version_id = ma_model.save_version(performance_metrics=metrics.get("ma", {}))
                model_versions["moving_average"] = ma_version_id
                
                # Save ARIMA model version
                arima_version_id = arima_model.save_version(performance_metrics=metrics.get("arima", {}))
                model_versions["arima"] = arima_version_id
                
                # Save GRU model version if available
                if gru_pred is not None and gru_model is not None:
                    gru_version_id = gru_model.save_version(performance_metrics=metrics.get("gru", {}))
                    model_versions["gru"] = gru_version_id
            except Exception as e:
                print(f"⚠️  Warning: Could not save model versions: {e}")
        else:
            print("DEBUG: Model versioning not available, skipping")
        
        # --- Save forecast to MongoDB ---
        # Format forecast dates as ISO strings
        forecast_dates_iso = [d.isoformat() for d in forecast_dates]
        
        forecast_doc = {
            "timestamp": datetime.utcnow(),
            "horizon": horizon,
            "use_gru": use_gru,
            "forecast_dates": forecast_dates_iso,
            "predictions": {
                "dates": forecast_dates_iso,  # Include dates in predictions for frontend compatibility
                "moving_average": ma_pred.tolist(),
                "arima": arima_pred.tolist(),
                "gru": gru_pred.tolist() if gru_pred is not None else None,
                "ensemble": ensemble_pred.tolist(),
            },
            "metrics": metrics,
            "evaluated": False,  # Will be set to True when evaluated
            "model_type": "ensemble",  # Primary model type
            "model_versions": model_versions,  # Track model versions used
            "ensemble_weights": adaptive_ensemble.get_current_weights() if adaptive_ensemble and hasattr(adaptive_ensemble, 'get_current_weights') else None
        }

        # Also save to predictions collection for evaluation
        predictions_doc = forecast_doc.copy()
        predictions_doc["prediction_id"] = None  # Will be set after insert
        
        forecast_result = db.get_collection("btc_forecasts").insert_one(forecast_doc)
        predictions_doc["_id"] = forecast_result.inserted_id
        
        # Save to predictions collection for evaluation tracking
        db.get_collection("predictions").insert_one(predictions_doc)
        
        print("✅ DEBUG: Forecast inserted successfully into btc_forecasts and predictions.")

        # Return response with dates inside predictions object for frontend compatibility
        return {
            "message": "Forecast generated successfully",
            "horizon": horizon,
            "use_gru": use_gru,
            "predictions": forecast_doc["predictions"],  # This includes "dates" field inside
            "forecast_dates": forecast_doc["forecast_dates"],  # Also include for backward compatibility
            "metrics": metrics,
            "prediction_id": str(forecast_result.inserted_id),
        }, 200

