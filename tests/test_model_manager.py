# tests/test_model_manager.py
"""
Tests for model versioning system.
"""
import os
import sys
import tempfile
import shutil
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from datetime import datetime
from backend.models.model_manager import ModelManager
from backend.models.moving_average import MovingAverageModel
from backend.models.arima_model import ARIMAModel

# Use temporary directory for tests
TEST_CHECKPOINT_DIR = tempfile.mkdtemp()


def test_save_and_load_moving_average():
    """Test saving and loading MovingAverageModel."""
    manager = ModelManager(checkpoint_base_dir=TEST_CHECKPOINT_DIR)
    
    # Create and train model
    series = np.array([100, 101, 102, 103, 104, 105])
    model = MovingAverageModel(window=3)
    model.fit(series)
    
    # Save model
    metrics = {"rmse": 0.5, "mae": 0.4}
    version_id = manager.save_model(
        model=model,
        model_type="moving_average",
        training_date=datetime.utcnow(),
        performance_metrics=metrics,
        model_params={"window": 3}
    )
    
    assert version_id is not None, "Version ID should be generated"
    
    # Load model
    loaded_model, metadata = manager.load_model(version_id)
    
    assert isinstance(loaded_model, MovingAverageModel), "Loaded model should be MovingAverageModel"
    assert loaded_model.window == 3, "Window parameter should match"
    assert metadata["performance_metrics"]["rmse"] == 0.5, "Metrics should match"
    
    # Verify predictions match
    original_pred = model.predict(2)
    loaded_pred = loaded_model.predict(2)
    np.testing.assert_array_almost_equal(original_pred, loaded_pred, decimal=5)
    
    print("✅ test_save_and_load_moving_average passed")


def test_list_models():
    """Test listing model versions."""
    manager = ModelManager(checkpoint_base_dir=TEST_CHECKPOINT_DIR)
    
    # Save multiple models
    for i in range(3):
        model = MovingAverageModel(window=i+3)
        model.fit(np.array([100, 101, 102, 103, 104]))
        manager.save_model(
            model=model,
            model_type="moving_average",
            training_date=datetime.utcnow(),
            performance_metrics={"rmse": float(i)}
        )
    
    # List models
    models = manager.list_models(model_type="moving_average")
    assert len(models) >= 3, "Should have at least 3 models"
    
    print("✅ test_list_models passed")


def test_get_latest_model():
    """Test getting latest model."""
    manager = ModelManager(checkpoint_base_dir=TEST_CHECKPOINT_DIR)
    
    # Save a model
    model = MovingAverageModel(window=5)
    model.fit(np.array([100, 101, 102, 103, 104]))
    version_id = manager.save_model(
        model=model,
        model_type="moving_average",
        training_date=datetime.utcnow(),
        performance_metrics={"rmse": 1.0}
    )
    
    # Get latest
    latest = manager.get_latest_model("moving_average")
    assert latest is not None, "Should return latest model"
    assert latest["version_id"] == version_id, "Should return the saved model"
    
    print("✅ test_get_latest_model passed")


def test_set_active_version():
    """Test setting active model version."""
    manager = ModelManager(checkpoint_base_dir=TEST_CHECKPOINT_DIR)
    
    # Save two models
    model1 = MovingAverageModel(window=3)
    model1.fit(np.array([100, 101, 102, 103, 104]))
    v1 = manager.save_model(
        model=model1,
        model_type="moving_average",
        training_date=datetime.utcnow()
    )
    
    model2 = MovingAverageModel(window=5)
    model2.fit(np.array([100, 101, 102, 103, 104]))
    v2 = manager.save_model(
        model=model2,
        model_type="moving_average",
        training_date=datetime.utcnow()
    )
    
    # Set v1 as active
    result = manager.set_active_version(v1)
    assert result, "Should successfully set active version"
    
    # Check v1 is active
    latest = manager.get_latest_model("moving_average", active_only=True)
    assert latest["version_id"] == v1, "v1 should be active"
    
    # Set v2 as active
    manager.set_active_version(v2)
    latest = manager.get_latest_model("moving_average", active_only=True)
    assert latest["version_id"] == v2, "v2 should now be active"
    
    print("✅ test_set_active_version passed")


def test_model_save_version_method():
    """Test the save_version method on BaseModel."""
    model = MovingAverageModel(window=4)
    series = np.array([100, 101, 102, 103, 104, 105])
    model.fit(series)
    
    # Use the save_version method from BaseModel
    version_id = model.save_version(
        performance_metrics={"rmse": 0.6, "mae": 0.5}
    )
    
    assert version_id is not None, "Should return version ID"
    
    # Verify it was saved
    manager = ModelManager(checkpoint_base_dir=TEST_CHECKPOINT_DIR)
    metadata = manager.get_latest_model("moving_average")
    assert metadata is not None, "Model should be saved"
    
    print("✅ test_model_save_version_method passed")


def cleanup():
    """Clean up test files."""
    if os.path.exists(TEST_CHECKPOINT_DIR):
        shutil.rmtree(TEST_CHECKPOINT_DIR)
    print("🧹 Cleanup complete")


if __name__ == "__main__":
    try:
        test_save_and_load_moving_average()
        test_list_models()
        test_get_latest_model()
        test_set_active_version()
        test_model_save_version_method()
        print("\n✅ All model manager tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup()




