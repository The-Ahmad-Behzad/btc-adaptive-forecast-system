# tests/test_adaptive_ensemble.py
"""
Tests for adaptive ensemble.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from datetime import datetime, timedelta
from backend.models.adaptive_ensemble import AdaptiveEnsemble


def test_adaptive_ensemble_weights():
    """Test adaptive weighting."""
    ensemble = AdaptiveEnsemble()
    
    # Manually record some errors
    ensemble.record_error("moving_average", rmse=10.0, mae=8.0, mape=2.0)
    ensemble.record_error("arima", rmse=5.0, mae=4.0, mape=1.0)
    
    # ARIMA should have higher weight (lower RMSE)
    weights = ensemble.calculate_weights(["moving_average", "arima"])
    
    assert "moving_average" in weights
    assert "arima" in weights
    assert weights["arima"] > weights["moving_average"], "Better model should have higher weight"
    
    print("✅ test_adaptive_ensemble_weights passed")


def test_combine_predictions():
    """Test prediction combination."""
    ensemble = AdaptiveEnsemble()
    
    # Record errors to set up weights
    ensemble.record_error("moving_average", rmse=10.0, mae=8.0, mape=2.0)
    ensemble.record_error("arima", rmse=5.0, mae=4.0, mape=1.0)
    
    predictions = {
        "moving_average": np.array([100, 101, 102]),
        "arima": np.array([105, 106, 107])
    }
    
    combined = ensemble.combine_predictions(predictions)
    
    assert len(combined) == 3
    # Combined should be between the two predictions
    assert combined[0] > 100 and combined[0] < 110
    
    print("✅ test_combine_predictions passed")


if __name__ == "__main__":
    try:
        test_adaptive_ensemble_weights()
        test_combine_predictions()
        print("\n✅ All adaptive ensemble tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()




