# backend/services/evaluator.py
"""
Continuous evaluation service that automatically evaluates predictions when ground truth becomes available.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple
import numpy as np
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from backend.api.db import get_db
from backend.models.model_manager import ModelManager

logger = logging.getLogger(__name__)


class PredictionEvaluator:
    """Evaluates model predictions against ground truth data."""
    
    def __init__(self):
        """Initialize evaluator."""
        self.db = get_db()
        self.predictions_collection = self.db.get_collection("predictions")
        self.evaluation_collection = self.db.get_collection("evaluation_metrics")
        self.historical_collection = self.db.get_collection("btc_historical")
        self.model_manager = ModelManager()
    
    def compute_metrics(
        self,
        true_values: np.ndarray,
        predicted_values: np.ndarray
    ) -> Dict[str, float]:
        """
        Compute evaluation metrics.
        
        Args:
            true_values: Ground truth values
            predicted_values: Predicted values
            
        Returns:
            Dictionary with RMSE, MAE, MAPE
        """
        if len(true_values) != len(predicted_values):
            raise ValueError(f"True and predicted arrays must have same length: {len(true_values)} vs {len(predicted_values)}")
        
        if len(true_values) == 0:
            return {"rmse": 0.0, "mae": 0.0, "mape": 0.0}
        
        # Filter out zeros and invalid values for MAPE
        valid_mask = (true_values != 0) & np.isfinite(true_values) & np.isfinite(predicted_values)
        
        rmse = float(root_mean_squared_error(true_values, predicted_values))
        mae = float(mean_absolute_error(true_values, predicted_values))
        
        if np.any(valid_mask):
            mape = float(np.mean(np.abs((true_values[valid_mask] - predicted_values[valid_mask]) / true_values[valid_mask])) * 100)
        else:
            mape = 0.0
        
        return {
            "rmse": rmse,
            "mae": mae,
            "mape": mape
        }
    
    def find_unmatched_predictions(self, days_back: int = 7) -> List[Dict]:
        """
        Find predictions that don't have corresponding evaluations yet.
        
        Args:
            days_back: How many days back to check
            
        Returns:
            List of prediction documents that need evaluation
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        # Find predictions that haven't been evaluated
        predictions = list(self.predictions_collection.find({
            "timestamp": {"$gte": cutoff_date},
            "evaluated": {"$ne": True}
        }))
        
        logger.info(f"Found {len(predictions)} pending predictions (last {days_back} days)")
        if len(predictions) > 0:
            logger.info(f"Sample prediction dates: {predictions[0].get('forecast_dates', [])[:3] if predictions[0].get('forecast_dates') else 'N/A'}")
        
        return predictions
    
    def evaluate_prediction(
        self,
        prediction_id: str,
        prediction_doc: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Evaluate a single prediction against ground truth.
        
        Args:
            prediction_id: MongoDB _id of the prediction document
            prediction_doc: Optional prediction document (if already fetched)
            
        Returns:
            Evaluation document or None if ground truth not available
        """
        if prediction_doc is None:
            prediction_doc = self.predictions_collection.find_one({"_id": prediction_id})
        
        if not prediction_doc:
            logger.warning(f"Prediction {prediction_id} not found")
            return None
        
        # Extract prediction data
        predictions_dict = prediction_doc.get("predictions", {})
        forecast_dates = prediction_doc.get("forecast_dates", [])
        model_version = prediction_doc.get("model_version", "unknown")
        model_type = prediction_doc.get("model_type", "unknown")
        
        if not forecast_dates:
            logger.warning(f"Prediction {prediction_id} has no forecast dates")
            return None
        
        # Get ground truth for these dates
        true_values_list = []
        matched_dates = []
        predicted_values_list = []
        
        for i, date_str in enumerate(forecast_dates):
            try:
                if isinstance(date_str, str):
                    date_obj = datetime.fromisoformat(date_str.replace("Z", ""))
                else:
                    date_obj = date_str
                
                # Query historical data for this date
                # Use capital letter field name (Date) as stored by ingestion
                date_str_formatted = date_obj.strftime("%Y-%m-%d")
                historical = self.historical_collection.find_one({"Date": date_str_formatted})
                
                # Also try lowercase for compatibility
                if not historical:
                    historical = self.historical_collection.find_one({"date": date_str_formatted})
                
                # Support both capital and lowercase field names
                close_price = historical.get("Close") if historical else None
                if not close_price and historical:
                    close_price = historical.get("close")
                
                if historical and close_price is not None:
                    true_value = float(close_price)
                    true_values_list.append(true_value)
                    matched_dates.append(date_obj)
                    
                    # Get corresponding prediction (use ensemble if available, else first available)
                    pred_value = None
                    if "ensemble" in predictions_dict:
                        pred_value = predictions_dict["ensemble"][i]
                    elif "arima" in predictions_dict:
                        pred_value = predictions_dict["arima"][i]
                    elif "moving_average" in predictions_dict:
                        pred_value = predictions_dict["moving_average"][i]
                    
                    if pred_value is not None:
                        predicted_values_list.append(float(pred_value))
                    else:
                        logger.warning(f"No prediction value found for date {date_str}")
            except Exception as e:
                logger.warning(f"Error processing date {date_str}: {e}")
                continue
        
        if len(true_values_list) == 0 or len(predicted_values_list) == 0:
            logger.info(f"No ground truth available yet for prediction {prediction_id}")
            logger.info(f"  Forecast dates: {forecast_dates[:5]}... (showing first 5)")
            logger.info(f"  Matched dates: {len(matched_dates)}, True values: {len(true_values_list)}, Predicted values: {len(predicted_values_list)}")
            return None
        
        if len(true_values_list) != len(predicted_values_list):
            # Truncate to minimum length
            min_len = min(len(true_values_list), len(predicted_values_list))
            true_values_list = true_values_list[:min_len]
            predicted_values_list = predicted_values_list[:min_len]
        
        true_values = np.array(true_values_list)
        predicted_values = np.array(predicted_values_list)
        
        # Compute metrics
        metrics = self.compute_metrics(true_values, predicted_values)
        
        # Create evaluation document
        evaluation_doc = {
            "prediction_id": prediction_id,
            "model_version": model_version,
            "model_type": model_type,
            "timestamp": datetime.utcnow(),
            "prediction_date": prediction_doc.get("timestamp"),
            "num_evaluated_points": len(true_values),
            "evaluation_dates": [d.isoformat() for d in matched_dates],
            **metrics,
            "true_values": true_values_list,
            "predicted_values": predicted_values_list
        }
        
        # Save evaluation
        self.evaluation_collection.insert_one(evaluation_doc)
        
        # Mark prediction as evaluated
        self.predictions_collection.update_one(
            {"_id": prediction_id},
            {"$set": {"evaluated": True, "evaluation_timestamp": datetime.utcnow()}}
        )
        
        # Update model version metrics
        if model_version and model_version != "unknown":
            self._update_model_version_metrics(model_version, metrics)
        
        logger.info(f"Evaluated prediction {prediction_id}: RMSE={metrics['rmse']:.2f}, MAE={metrics['mae']:.2f}")
        
        return evaluation_doc
    
    def _update_model_version_metrics(self, version_id: str, metrics: Dict[str, float]):
        """
        Update performance metrics for a model version.
        
        Args:
            version_id: Model version ID
            metrics: Evaluation metrics
        """
        try:
            self.model_manager.update_model_metrics(version_id, metrics)
        except Exception as e:
            logger.warning(f"Failed to update model version metrics for {version_id}: {e}")
    
    def evaluate_all_pending(self, days_back: int = 7) -> Tuple[int, int]:
        """
        Evaluate all pending predictions.
        
        Args:
            days_back: How many days back to check
            
        Returns:
            Tuple of (evaluated_count, pending_count)
        """
        pending_predictions = self.find_unmatched_predictions(days_back=days_back)
        
        evaluated = 0
        for pred_doc in pending_predictions:
            try:
                result = self.evaluate_prediction(pred_doc["_id"], pred_doc)
                if result:
                    evaluated += 1
            except Exception as e:
                logger.error(f"Error evaluating prediction {pred_doc.get('_id')}: {e}", exc_info=True)
        
        remaining = len(pending_predictions) - evaluated
        
        logger.info(f"Evaluated {evaluated} predictions, {remaining} still pending")
        
        return evaluated, remaining
    
    def get_model_performance_summary(
        self,
        model_type: Optional[str] = None,
        days_back: int = 30
    ) -> Dict:
        """
        Get performance summary for models.
        
        Args:
            model_type: Filter by model type (optional)
            days_back: How many days back to aggregate
            
        Returns:
            Summary dictionary
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        query = {"timestamp": {"$gte": cutoff_date}}
        if model_type:
            query["model_type"] = model_type
        
        evaluations = list(self.evaluation_collection.find(query))
        
        if not evaluations:
            return {
                "count": 0,
                "avg_rmse": 0.0,
                "avg_mae": 0.0,
                "avg_mape": 0.0
            }
        
        avg_rmse = np.mean([e.get("rmse", 0) for e in evaluations])
        avg_mae = np.mean([e.get("mae", 0) for e in evaluations])
        avg_mape = np.mean([e.get("mape", 0) for e in evaluations])
        
        return {
            "count": len(evaluations),
            "avg_rmse": float(avg_rmse),
            "avg_mae": float(avg_mae),
            "avg_mape": float(avg_mape),
            "latest_evaluation": evaluations[-1].get("timestamp") if evaluations else None
        }


def auto_evaluate_predictions(days_back: int = 7):
    """
    Convenience function to automatically evaluate pending predictions.
    
    Args:
        days_back: How many days back to check
    """
    evaluator = PredictionEvaluator()
    evaluated, pending = evaluator.evaluate_all_pending(days_back=days_back)
    return evaluated, pending




