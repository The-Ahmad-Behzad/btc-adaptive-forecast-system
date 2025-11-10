# tests/test_adaptive_learning.py
"""
Tests for adaptive learning mechanisms.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from datetime import datetime, timedelta
from backend.models.adaptive_learning import RollingWindowTrainer, IncrementalUpdater
from backend.models.moving_average import MovingAverageModel


def test_rolling_window_trainer():
    """Test rolling window training."""
    trainer = RollingWindowTrainer(window_days=30, retrain_interval_days=7)
    
    # Create test data
    dates = [datetime.now() - timedelta(days=i) for i in range(100, 0, -1)]
    series = np.array([100 + i * 0.1 + np.random.randn() * 0.5 for i in range(100)])
    
    # Test training window extraction
    windowed_series, windowed_dates = trainer.get_training_window(series, dates)
    assert len(windowed_series) <= len(series), "Windowed series should not exceed original"
    
    # Test model training
    model = trainer.train_with_rolling_window(
        model_type="moving_average",
        series=series,
        dates=dates,
        model_params={"window": 5}
    )
    
    assert isinstance(model, MovingAverageModel), "Should return MovingAverageModel"
    assert model.window == 5, "Window parameter should be set"
    
    # Test predictions
    pred = model.predict(3)
    assert len(pred) == 3, "Should predict 3 steps"
    
    print("✅ test_rolling_window_trainer passed")


def test_should_retrain():
    """Test retraining decision logic."""
    trainer = RollingWindowTrainer(retrain_interval_days=7)
    
    # First check should return True
    now = datetime.now()
    assert trainer.should_retrain(now) == True, "Should retrain if never retrained"
    
    # Set last retrain date
    trainer.last_retrain_date = now - timedelta(days=8)
    assert trainer.should_retrain(now) == True, "Should retrain if 8 days passed"
    
    trainer.last_retrain_date = now - timedelta(days=3)
    assert trainer.should_retrain(now) == False, "Should not retrain if only 3 days passed"
    
    print("✅ test_should_retrain passed")


def test_incremental_update_moving_average():
    """Test incremental updates for MovingAverage."""
    model = MovingAverageModel(window=5)
    series = np.array([100, 101, 102, 103, 104, 105])
    model.fit(series)
    
    # Update with new data
    new_data = np.array([106, 107])
    updated_model = IncrementalUpdater.update_moving_average(model, new_data)
    
    assert len(updated_model.history) == len(series) + len(new_data), "History should be extended"
    assert updated_model.history[-1] == 107, "Last value should be new data"
    
    print("✅ test_incremental_update_moving_average passed")


def test_gru_fine_tune():
    """Test GRU fine-tuning."""
    try:
        from backend.models.gru_model import GRUForecaster
        
        # Create and train model
        series = np.cumsum(np.random.randn(100)) + 100
        model = GRUForecaster(lookback=10, epochs=5)
        model.fit(series)
        
        # Fine-tune on new data
        new_data = np.array([series[-1] + 0.5, series[-1] + 1.0, series[-1] + 1.5])
        original_pred = model.predict(1)
        
        model.fine_tune(new_data, epochs=2, learning_rate=0.0001)
        
        # Should still be able to predict
        fine_tuned_pred = model.predict(1)
        assert len(fine_tuned_pred) == 1, "Should still predict after fine-tuning"
        
        print("✅ test_gru_fine_tune passed")
    except ImportError:
        print("⚠️  GRU not available, skipping fine-tune test")


if __name__ == "__main__":
    try:
        test_rolling_window_trainer()
        test_should_retrain()
        test_incremental_update_moving_average()
        test_gru_fine_tune()
        print("\n✅ All adaptive learning tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()




