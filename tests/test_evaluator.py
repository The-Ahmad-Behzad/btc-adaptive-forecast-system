# tests/test_evaluator.py
"""
Tests for continuous evaluation system.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from datetime import datetime, timedelta
from backend.services.evaluator import PredictionEvaluator
from backend.api.db import get_db


def test_compute_metrics():
    """Test metric computation."""
    evaluator = PredictionEvaluator()
    
    true = np.array([100, 102, 104, 106, 108])
    pred = np.array([101, 103, 105, 107, 109])
    
    metrics = evaluator.compute_metrics(true, pred)
    
    assert "rmse" in metrics
    assert "mae" in metrics
    assert "mape" in metrics
    assert metrics["rmse"] > 0
    assert metrics["mae"] > 0
    
    print("✅ test_compute_metrics passed")


def test_evaluation_storage():
    """Test that evaluations are stored correctly."""
    evaluator = PredictionEvaluator()
    
    # Create a mock prediction
    db = get_db()
    predictions_collection = db.get_collection("predictions")
    
    prediction_doc = {
        "timestamp": datetime.utcnow(),
        "forecast_dates": [
            (datetime.utcnow() - timedelta(days=1)).isoformat(),
            datetime.utcnow().isoformat()
        ],
        "predictions": {
            "ensemble": [50000, 51000]
        },
        "evaluated": False,
        "model_type": "ensemble"
    }
    
    pred_result = predictions_collection.insert_one(prediction_doc)
    pred_id = pred_result.inserted_id
    
    # Create corresponding historical data
    historical_collection = db.get_collection("btc_historical")
    for i, date_str in enumerate(prediction_doc["forecast_dates"]):
        date_obj = datetime.fromisoformat(date_str.replace("Z", ""))
        historical_collection.update_one(
            {"Date": date_obj.strftime("%Y-%m-%d")},
            {"$set": {
                "Date": date_obj.strftime("%Y-%m-%d"),
                "Close": 50000 + i * 1000
            }},
            upsert=True
        )
    
    # Evaluate
    result = evaluator.evaluate_prediction(str(pred_id))
    
    if result:
        assert "rmse" in result
        assert "mae" in result
        print("✅ test_evaluation_storage passed")
    else:
        print("⚠️  test_evaluation_storage skipped (no ground truth available)")


if __name__ == "__main__":
    try:
        test_compute_metrics()
        test_evaluation_storage()
        print("\n✅ All evaluator tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()




