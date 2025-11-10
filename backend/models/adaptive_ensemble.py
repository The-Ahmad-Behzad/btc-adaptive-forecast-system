# backend/models/adaptive_ensemble.py
"""
Adaptive ensemble model that dynamically adjusts weights based on recent performance.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import deque
from backend.api.db import get_db


class AdaptiveEnsemble:
    """
    Ensemble that adaptively weights models based on recent error trends.
    Uses exponential decay to give more weight to recent performance.
    """
    
    def __init__(
        self,
        decay_factor: float = 0.95,
        min_weight: float = 0.05,
        max_weight: float = 0.70,
        performance_window_days: int = 30
    ):
        """
        Initialize adaptive ensemble.
        
        Args:
            decay_factor: Exponential decay factor for weighting errors (0-1, higher = more weight to recent)
            min_weight: Minimum weight any model can have
            max_weight: Maximum weight any model can have
            performance_window_days: Days of performance history to consider
        """
        self.decay_factor = decay_factor
        self.min_weight = min_weight
        self.max_weight = max_weight
        self.performance_window_days = performance_window_days
        
        # Store recent errors per model
        self.model_errors: Dict[str, deque] = {}
        self.error_dates: Dict[str, deque] = {}
        self.weights: Dict[str, float] = {}
        
        self.db = get_db()
        self.eval_collection = self.db.get_collection("evaluation_metrics")
    
    def _calculate_decayed_rmse(self, model_name: str) -> float:
        """
        Calculate RMSE with exponential decay weighting.
        
        Args:
            model_name: Name of the model
            
        Returns:
            Decayed RMSE value (lower is better)
        """
        if model_name not in self.model_errors or len(self.model_errors[model_name]) == 0:
            return 1.0  # Default high error if no data
        
        errors = list(self.model_errors[model_name])
        dates = list(self.error_dates[model_name])
        
        if not dates:
            return np.mean([e["rmse"] for e in errors])
        
        # Calculate decay weights (more recent = higher weight)
        most_recent = max(dates)
        weights = []
        
        for date, error in zip(dates, errors):
            days_ago = (most_recent - date).days
            weight = self.decay_factor ** days_ago
            weights.append(weight)
        
        weights = np.array(weights)
        weights = weights / weights.sum()  # Normalize
        
        # Weighted average RMSE
        rmses = np.array([e["rmse"] for e in errors])
        decayed_rmse = np.average(rmses, weights=weights)
        
        return decayed_rmse
    
    def update_errors_from_db(self, days_back: Optional[int] = None):
        """
        Update error history from evaluation_metrics collection.
        
        Args:
            days_back: Number of days to look back (default: performance_window_days)
        """
        if days_back is None:
            days_back = self.performance_window_days
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        # Query recent evaluations
        evaluations = list(self.eval_collection.find({
            "timestamp": {"$gte": cutoff_date}
        }).sort("timestamp", 1))
        
        # Initialize deques if needed
        model_names = set()
        for eval_doc in evaluations:
            model_version = eval_doc.get("model_version", "")
            # Extract model type from version ID or metadata
            model_type = eval_doc.get("model_type", "unknown")
            model_names.add(model_type)
            
            if model_type not in self.model_errors:
                self.model_errors[model_type] = deque(maxlen=1000)
                self.error_dates[model_type] = deque(maxlen=1000)
        
        # Populate error history
        for eval_doc in evaluations:
            model_type = eval_doc.get("model_type", "unknown")
            timestamp = eval_doc.get("timestamp")
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace("Z", ""))
            
            error_info = {
                "rmse": eval_doc.get("rmse", 1.0),
                "mae": eval_doc.get("mae", 1.0),
                "mape": eval_doc.get("mape", 1.0)
            }
            
            self.model_errors[model_type].append(error_info)
            self.error_dates[model_type].append(timestamp)
    
    def calculate_weights(self, model_names: List[str]) -> Dict[str, float]:
        """
        Calculate adaptive weights for given models.
        
        Args:
            model_names: List of model names to weight
            
        Returns:
            Dictionary mapping model names to weights
        """
        # Update errors from database
        self.update_errors_from_db()
        
        # Calculate decayed RMSE for each model
        model_scores = {}
        for model_name in model_names:
            decayed_rmse = self._calculate_decayed_rmse(model_name)
            # Invert RMSE (lower is better, so we want higher weight)
            model_scores[model_name] = 1.0 / (decayed_rmse + 1e-6)  # Add small epsilon to avoid division by zero
        
        # Normalize scores to get weights
        total_score = sum(model_scores.values())
        if total_score == 0:
            # Equal weights if no performance data
            return {name: 1.0 / len(model_names) for name in model_names}
        
        raw_weights = {name: score / total_score for name, score in model_scores.items()}
        
        # Apply min/max constraints
        constrained_weights = {}
        for name, weight in raw_weights.items():
            constrained_weights[name] = max(self.min_weight, min(self.max_weight, weight))
        
        # Renormalize to ensure weights sum to 1
        total_weight = sum(constrained_weights.values())
        if total_weight > 0:
            constrained_weights = {name: w / total_weight for name, w in constrained_weights.items()}
        
        self.weights = constrained_weights
        return constrained_weights
    
    def combine_predictions(
        self,
        predictions: Dict[str, np.ndarray],
        model_names: Optional[List[str]] = None
    ) -> np.ndarray:
        """
        Combine predictions using adaptive weights.
        
        Args:
            predictions: Dictionary mapping model names to prediction arrays
            model_names: Optional list of model names to use (default: all in predictions)
            
        Returns:
            Weighted ensemble prediction
        """
        if model_names is None:
            model_names = list(predictions.keys())
        
        if len(model_names) == 0:
            raise ValueError("No predictions provided")
        
        # Calculate weights
        weights = self.calculate_weights(model_names)
        
        # Get first prediction to determine length
        first_pred = predictions[model_names[0]]
        ensemble = np.zeros_like(first_pred)
        
        # Weighted combination
        for model_name in model_names:
            if model_name in predictions:
                weight = weights.get(model_name, 0.0)
                ensemble += weight * predictions[model_name]
        
        return ensemble
    
    def get_current_weights(self) -> Dict[str, float]:
        """Get current model weights."""
        return self.weights.copy() if self.weights else {}
    
    def record_error(
        self,
        model_name: str,
        rmse: float,
        mae: float,
        mape: float,
        timestamp: Optional[datetime] = None
    ):
        """
        Manually record an error for a model (alternative to DB update).
        
        Args:
            model_name: Name of the model
            rmse: RMSE value
            mae: MAE value
            mape: MAPE value
            timestamp: Timestamp of the error (default: now)
        """
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        if model_name not in self.model_errors:
            self.model_errors[model_name] = deque(maxlen=1000)
            self.error_dates[model_name] = deque(maxlen=1000)
        
        error_info = {"rmse": rmse, "mae": mae, "mape": mape}
        self.model_errors[model_name].append(error_info)
        self.error_dates[model_name].append(timestamp)


def combine_predictions_adaptive(
    ma_pred: np.ndarray,
    arima_pred: np.ndarray,
    gru_pred: Optional[np.ndarray] = None,
    ensemble: Optional[AdaptiveEnsemble] = None
) -> np.ndarray:
    """
    Convenience function for adaptive ensemble combination.
    Falls back to simple average if adaptive ensemble not provided.
    
    Args:
        ma_pred: Moving average predictions
        arima_pred: ARIMA predictions
        gru_pred: Optional GRU predictions
        ensemble: Optional AdaptiveEnsemble instance
        
    Returns:
        Combined predictions
    """
    predictions = {
        "moving_average": ma_pred,
        "arima": arima_pred
    }
    
    if gru_pred is not None:
        predictions["gru"] = gru_pred
    
    if ensemble is None:
        # Fallback to simple average
        if gru_pred is not None:
            return 0.4 * arima_pred + 0.4 * ma_pred + 0.2 * gru_pred
        else:
            return 0.5 * arima_pred + 0.5 * ma_pred
    
    return ensemble.combine_predictions(predictions)




