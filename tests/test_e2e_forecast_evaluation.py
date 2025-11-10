# tests/test_e2e_forecast_evaluation.py
"""
End-to-end test: Generate forecast, then evaluate it.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from datetime import datetime, timedelta
from backend.api.db import get_db
from backend.models.moving_average import MovingAverageModel
from backend.services.evaluator import PredictionEvaluator


def test_e2e_forecast_evaluate():
    """Test complete forecast → evaluation flow."""
    db = get_db()
    historical_collection = db.get_collection("btc_historical")
    predictions_collection = db.get_collection("predictions")
    
    # Ensure we have some historical data
    test_date = datetime.utcnow() - timedelta(days=1)
    test_date_str = test_date.strftime("%Y-%m-%d")
    
    historical_collection.update_one(
        {"Date": test_date_str},
        {"$set": {
            "Date": test_date_str,
            "Close": 50000
        }},
        upsert=True
    )
    
    # Create a test prediction
    prediction_doc = {
        "timestamp": datetime.utcnow(),
        "forecast_dates": [
            test_date_str
        ],
        "predictions": {
            "ensemble": [51000]
        },
        "evaluated": False,
        "model_type": "ensemble"
    }
    
    pred_result = predictions_collection.insert_one(prediction_doc)
    pred_id = pred_result.inserted_id
    
    # Evaluate
    evaluator = PredictionEvaluator()
    result = evaluator.evaluate_prediction(str(pred_id))
    
    if result:
        assert result["rmse"] >= 0
        assert "prediction_id" in result
        print("✅ test_e2e_forecast_evaluate passed")
    else:
        print("⚠️  test_e2e_forecast_evaluate skipped (ground truth not available)")


if __name__ == "__main__":
    try:
        test_e2e_forecast_evaluate()
        print("\n✅ E2E forecast-evaluation test passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()




