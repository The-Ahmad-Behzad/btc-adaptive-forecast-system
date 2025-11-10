#!/usr/bin/env python3
"""
Retrospective Evaluation Script

Generates predictions for the last N days using historical data up to each day,
then evaluates them against ground truth and stores the results.

This populates the monitoring dashboard with evaluation data for demonstration.
"""
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import numpy as np
from datetime import datetime, timedelta
import logging
from typing import List, Dict, Tuple

from backend.api.db import get_db
from backend.models.moving_average import MovingAverageModel
from backend.models.arima_model import ARIMAModel
from backend.models.ensemble import combine_predictions
from backend.services.evaluator import PredictionEvaluator

# Try to import GRU
try:
    from backend.models.gru_model import GRUForecaster
    use_gru = True
except ImportError:
    GRUForecaster = None
    use_gru = False

# Try to import adaptive ensemble
try:
    from backend.models.adaptive_ensemble import AdaptiveEnsemble
    use_adaptive_ensemble = True
except ImportError:
    AdaptiveEnsemble = None
    use_adaptive_ensemble = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def parse_date(date_str):
    """Parse date string to datetime object."""
    if isinstance(date_str, datetime):
        return date_str
    if isinstance(date_str, str):
        try:
            if "T" in date_str or "Z" in date_str:
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            else:
                return datetime.strptime(date_str, "%Y-%m-%d")
        except Exception:
            return None
    return None


def get_historical_data_up_to(cutoff_date: datetime, limit: int = 200) -> Tuple[np.ndarray, List[datetime]]:
    """
    Get historical data up to (but not including) the cutoff date.
    
    Returns:
        Tuple of (price_series, dates_list)
    """
    db = get_db()
    coll = db.get_collection("btc_historical")
    
    # Format cutoff date for query
    cutoff_str = cutoff_date.strftime("%Y-%m-%d")
    
    # Get all data before cutoff date
    data = list(
        coll.find(
            {"Date": {"$lt": cutoff_str}},
            {"_id": 0, "Date": 1, "Close": 1}
        )
        .sort("Date", 1)  # Ascending order
        .limit(limit)
    )
    
    if not data:
        return None, None
    
    # Extract prices and dates
    prices = []
    dates = []
    for d in data:
        close_price = d.get("Close") or d.get("close")
        if close_price is not None:
            prices.append(float(close_price))
            date_str = d.get("Date") or d.get("date")
            if date_str:
                date_obj = parse_date(date_str)
                if date_obj:
                    dates.append(date_obj)
    
    if len(prices) < 10:
        logger.warning(f"Not enough historical data: {len(prices)} points")
        return None, None
    
    return np.array(prices), dates


def get_actual_price_for_date(target_date: datetime) -> float:
    """Get actual closing price for a specific date."""
    db = get_db()
    coll = db.get_collection("btc_historical")
    
    date_str = target_date.strftime("%Y-%m-%d")
    doc = coll.find_one({"Date": date_str})
    
    if not doc:
        # Try lowercase
        doc = coll.find_one({"date": date_str})
    
    if doc:
        close_price = doc.get("Close") or doc.get("close")
        if close_price is not None:
            return float(close_price)
    
    return None


def generate_retrospective_forecast(
    target_date: datetime,
    training_series: np.ndarray,
    use_gru_model: bool = False
) -> Dict:
    """
    Generate a 1-day forecast for target_date using training_series.
    
    Returns:
        Dictionary with predictions from all models
    """
    logger.info(f"Generating forecast for {target_date.strftime('%Y-%m-%d')} using {len(training_series)} data points")
    
    predictions = {}
    
    # Moving Average
    try:
        ma_model = MovingAverageModel(window=5).fit(training_series)
        ma_pred = ma_model.predict(1)
        predictions["moving_average"] = float(ma_pred[0])
    except Exception as e:
        logger.warning(f"Moving Average failed: {e}")
        predictions["moving_average"] = None
    
    # ARIMA
    try:
        arima_model = ARIMAModel(order=(2, 1, 2)).fit(training_series)
        arima_pred = arima_model.predict(1)
        predictions["arima"] = float(arima_pred[0])
    except Exception as e:
        logger.warning(f"ARIMA failed: {e}")
        predictions["arima"] = None
    
    # GRU (optional)
    gru_pred = None
    if use_gru_model and GRUForecaster is not None:
        try:
            lookback = min(max(10, len(training_series) // 10), 60)
            gru_model = GRUForecaster(lookback=lookback, epochs=20).fit(training_series)
            gru_pred = gru_model.predict(1)
            predictions["gru"] = float(gru_pred[0]) if gru_pred is not None else None
        except Exception as e:
            logger.warning(f"GRU failed: {e}")
            predictions["gru"] = None
    
    # Ensemble
    try:
        ma_val = predictions.get("moving_average")
        arima_val = predictions.get("arima")
        gru_val = predictions.get("gru")
        
        if ma_val is not None and arima_val is not None:
            if gru_val is not None:
                ensemble = 0.4 * arima_val + 0.4 * ma_val + 0.2 * gru_val
            else:
                ensemble = 0.5 * arima_val + 0.5 * ma_val
            predictions["ensemble"] = float(ensemble)
        else:
            predictions["ensemble"] = ma_val or arima_val or gru_val
    except Exception as e:
        logger.warning(f"Ensemble failed: {e}")
        predictions["ensemble"] = None
    
    return predictions


def store_prediction_and_evaluation(
    target_date: datetime,
    predictions: Dict,
    actual_price: float,
    db
) -> bool:
    """
    Store prediction and evaluation in MongoDB.
    
    Returns:
        True if successful, False otherwise
    """
    try:
        predictions_coll = db.get_collection("predictions")
        eval_coll = db.get_collection("evaluation_metrics")
        
        # Create prediction document
        forecast_dates_iso = [target_date.isoformat()]
        prediction_doc = {
            "timestamp": datetime.utcnow(),
            "horizon": 1,
            "use_gru": use_gru,
            "forecast_dates": forecast_dates_iso,
            "predictions": {
                "dates": forecast_dates_iso,
                "moving_average": [predictions.get("moving_average")] if predictions.get("moving_average") else None,
                "arima": [predictions.get("arima")] if predictions.get("arima") else None,
                "gru": [predictions.get("gru")] if predictions.get("gru") else None,
                "ensemble": [predictions.get("ensemble")] if predictions.get("ensemble") else None,
            },
            "evaluated": False,
            "model_type": "ensemble",
        }
        
        # Insert prediction
        pred_result = predictions_coll.insert_one(prediction_doc)
        prediction_id = pred_result.inserted_id
        
        # Compute metrics for each model
        evaluator = PredictionEvaluator()
        
        for model_type in ["moving_average", "arima", "gru", "ensemble"]:
            pred_value = predictions.get(model_type)
            if pred_value is None or actual_price is None:
                continue
            
            # Compute metrics
            true_vals = np.array([actual_price])
            pred_vals = np.array([pred_value])
            metrics = evaluator.compute_metrics(true_vals, pred_vals)
            
            # Create evaluation document
            eval_doc = {
                "prediction_id": prediction_id,
                "model_version": "retrospective",
                "model_type": model_type,
                "timestamp": datetime.utcnow(),
                "prediction_date": target_date,
                "num_evaluated_points": 1,
                "evaluation_dates": [target_date.isoformat()],
                "rmse": metrics["rmse"],
                "mae": metrics["mae"],
                "mape": metrics["mape"],
                "true_values": [actual_price],
                "predicted_values": [pred_value]
            }
            
            # Store evaluation
            eval_coll.insert_one(eval_doc)
            logger.info(f"Stored evaluation for {model_type}: RMSE={metrics['rmse']:.2f}, MAE={metrics['mae']:.2f}")
        
        # Mark prediction as evaluated
        predictions_coll.update_one(
            {"_id": prediction_id},
            {"$set": {"evaluated": True}}
        )
        
        return True
        
    except Exception as e:
        logger.error(f"Error storing prediction/evaluation: {e}", exc_info=True)
        return False


def run_retrospective_evaluation(days: int = 10, use_gru_model: bool = False):
    """
    Run retrospective evaluation for the last N days.
    
    Args:
        days: Number of days to evaluate (default: 10)
        use_gru_model: Whether to use GRU model (slower but more accurate)
    """
    logger.info(f"Starting retrospective evaluation for last {days} days")
    
    db = get_db()
    coll = db.get_collection("btc_historical")
    
    # Get the most recent date in the database
    last_doc = coll.find_one({}, sort=[("Date", -1)])
    if not last_doc:
        logger.error("No historical data found in database")
        return
    
    last_date_str = last_doc.get("Date") or last_doc.get("date")
    if not last_date_str:
        logger.error("Could not determine last date")
        return
    
    last_date = parse_date(last_date_str)
    if not last_date:
        logger.error(f"Could not parse last date: {last_date_str}")
        return
    
    logger.info(f"Last date in database: {last_date.strftime('%Y-%m-%d')}")
    
    # Generate target dates (last N days)
    target_dates = []
    for i in range(days):
        target_date = last_date - timedelta(days=i)
        target_dates.append(target_date)
    
    target_dates.reverse()  # Oldest first
    
    logger.info(f"Target dates: {[d.strftime('%Y-%m-%d') for d in target_dates]}")
    
    successful = 0
    failed = 0
    
    for target_date in target_dates:
        try:
            # Get training data (up to but not including target_date)
            training_series, training_dates = get_historical_data_up_to(target_date, limit=200)
            
            if training_series is None or len(training_series) < 10:
                logger.warning(f"Skipping {target_date.strftime('%Y-%m-%d')}: insufficient training data")
                failed += 1
                continue
            
            # Generate forecast
            predictions = generate_retrospective_forecast(
                target_date,
                training_series,
                use_gru_model=use_gru_model
            )
            
            # Get actual price
            actual_price = get_actual_price_for_date(target_date)
            
            if actual_price is None:
                logger.warning(f"No actual price found for {target_date.strftime('%Y-%m-%d')}")
                failed += 1
                continue
            
            logger.info(f"Target: {target_date.strftime('%Y-%m-%d')}, Actual: ${actual_price:.2f}, "
                       f"Predicted (Ensemble): ${predictions.get('ensemble', 'N/A')}")
            
            # Store prediction and evaluation
            if store_prediction_and_evaluation(target_date, predictions, actual_price, db):
                successful += 1
            else:
                failed += 1
                
        except Exception as e:
            logger.error(f"Error processing {target_date.strftime('%Y-%m-%d')}: {e}", exc_info=True)
            failed += 1
    
    logger.info(f"Retrospective evaluation complete: {successful} successful, {failed} failed")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate retrospective predictions and evaluations")
    parser.add_argument("--days", type=int, default=10, help="Number of days to evaluate (default: 10)")
    parser.add_argument("--use-gru", action="store_true", help="Use GRU model (slower but more accurate)")
    
    args = parser.parse_args()
    
    run_retrospective_evaluation(days=args.days, use_gru_model=args.use_gru)

