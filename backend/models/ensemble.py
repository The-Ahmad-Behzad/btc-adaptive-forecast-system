# backend/models/ensemble.py
"""
Ensemble prediction combination.
Can use adaptive ensemble if available, otherwise falls back to simple average.
"""
import numpy as np
from typing import Optional

# Import adaptive ensemble
try:
    from backend.models.adaptive_ensemble import combine_predictions_adaptive, AdaptiveEnsemble
    ADAPTIVE_AVAILABLE = True
except ImportError:
    ADAPTIVE_AVAILABLE = False


def combine_predictions(
    ma_pred,
    arima_pred,
    gru_pred=None,
    adaptive_ensemble: Optional[AdaptiveEnsemble] = None
):
    """
    Combine predictions from multiple models.
    
    Args:
        ma_pred: Moving average predictions
        arima_pred: ARIMA predictions
        gru_pred: Optional GRU predictions
        adaptive_ensemble: Optional AdaptiveEnsemble instance for dynamic weighting
        
    Returns:
        Combined ensemble predictions
    """
    if adaptive_ensemble is not None and ADAPTIVE_AVAILABLE:
        return combine_predictions_adaptive(
            ma_pred, arima_pred, gru_pred, adaptive_ensemble
        )
    
    # Fallback to simple average
    if gru_pred is not None:
        ensemble = 0.5 * arima_pred + 0.5 * ma_pred
        # ensemble = 0.4 * arima_pred + 0.4 * ma_pred + 0.2 * gru_pred
    else:
        ensemble = 0.5 * arima_pred + 0.5 * ma_pred
    return np.array(ensemble)

