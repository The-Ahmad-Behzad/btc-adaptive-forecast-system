# backend/api/evaluation.py
"""
API endpoints for evaluation and metrics.
"""
from flask_restful import Resource
from flask import request
from datetime import datetime, timedelta
from typing import Optional

from backend.services.evaluator import PredictionEvaluator, auto_evaluate_predictions
from backend.api.db import get_db


class Evaluation(Resource):
    """API endpoint for evaluation operations."""
    
    def post(self):
        """
        POST /api/evaluation/evaluate
        Manually trigger evaluation of pending predictions.
        
        Body (optional):
        {
            "prediction_id": "optional specific prediction to evaluate",
            "days_back": 7
        }
        """
        req = request.get_json(force=True) if request.is_json else {}
        prediction_id = req.get("prediction_id")
        days_back = int(req.get("days_back", 7))
        
        evaluator = PredictionEvaluator()
        
        if prediction_id:
            # Evaluate specific prediction
            result = evaluator.evaluate_prediction(prediction_id)
            if result:
                return {
                    "status": "success",
                    "evaluation": {
                        "rmse": result.get("rmse"),
                        "mae": result.get("mae"),
                        "mape": result.get("mape")
                    }
                }, 200
            else:
                return {"status": "no_ground_truth", "message": "Ground truth not available yet"}, 202
        else:
            # Evaluate all pending
            evaluated, pending = evaluator.evaluate_all_pending(days_back=days_back)
            return {
                "status": "success",
                "evaluated": evaluated,
                "pending": pending
            }, 200


class ModelPerformance(Resource):
    """API endpoint for model performance metrics."""
    
    def get(self):
        """
        GET /api/evaluation/performance?model_type=moving_average&days_back=30
        
        Query params:
            model_type: Optional model type filter
            days_back: Number of days to aggregate (default: 30)
        """
        model_type = request.args.get("model_type")
        days_back = int(request.args.get("days_back", 30))
        
        evaluator = PredictionEvaluator()
        summary = evaluator.get_model_performance_summary(
            model_type=model_type,
            days_back=days_back
        )
        
        return {
            "model_type": model_type or "all",
            "days_back": days_back,
            "summary": summary
        }, 200


class EvaluationHistory(Resource):
    """API endpoint for evaluation history."""
    
    def get(self):
        """
        GET /api/evaluation/history?model_type=arima&limit=50
        
        Query params:
            model_type: Optional model type filter
            limit: Maximum number of results (default: 50)
        """
        try:
            model_type = request.args.get("model_type")
            limit = int(request.args.get("limit", 50))
            
            db = get_db()
            eval_collection = db.get_collection("evaluation_metrics")
            
            query = {}
            if model_type:
                query["model_type"] = model_type
            
            evaluations = list(
                eval_collection.find(query)
                .sort("timestamp", -1)
                .limit(limit)
            )
            
            # Convert ObjectId and datetime to strings
            from bson import ObjectId
            import json
            
            serialized_evaluations = []
            for eval_doc in evaluations:
                try:
                    serialized_doc = {}
                    # Copy all fields
                    for key, value in eval_doc.items():
                        if key == "_id":
                            serialized_doc[key] = str(value)
                        elif isinstance(value, ObjectId):
                            serialized_doc[key] = str(value)
                        elif isinstance(value, datetime):
                            serialized_doc[key] = value.isoformat()
                        elif isinstance(value, list):
                            # Handle lists that might contain datetime objects or ObjectIds
                            serialized_list = []
                            for item in value:
                                if isinstance(item, datetime):
                                    serialized_list.append(item.isoformat())
                                elif isinstance(item, ObjectId):
                                    serialized_list.append(str(item))
                                elif isinstance(item, (int, float, str, bool)) or item is None:
                                    serialized_list.append(item)
                                else:
                                    # Try to convert to string for other types
                                    try:
                                        serialized_list.append(str(item))
                                    except:
                                        serialized_list.append(None)
                            serialized_doc[key] = serialized_list
                        elif hasattr(value, 'isoformat'):  # Handle other datetime-like objects
                            serialized_doc[key] = value.isoformat()
                        elif isinstance(value, (int, float, str, bool)) or value is None:
                            serialized_doc[key] = value
                        else:
                            # Try to convert to string for unknown types
                            try:
                                serialized_doc[key] = str(value)
                            except:
                                serialized_doc[key] = None
                    
                    serialized_evaluations.append(serialized_doc)
                except Exception as e:
                    # Skip documents that can't be serialized, but log the error
                    import logging
                    logging.getLogger(__name__).warning(f"Failed to serialize evaluation document: {e}", exc_info=True)
                    continue
            
            return {
                "count": len(serialized_evaluations),
                "evaluations": serialized_evaluations
            }, 200
        except Exception as e:
            import logging
            logging.getLogger(__name__).error(f"Error in EvaluationHistory endpoint: {e}", exc_info=True)
            return {
                "error": str(e),
                "count": 0,
                "evaluations": []
            }, 500


class RetrospectiveEvaluation(Resource):
    """API endpoint for triggering retrospective evaluation."""
    
    def post(self):
        """
        POST /api/evaluation/retrospective
        
        Body (optional):
        {
            "days": 10,
            "use_gru": false
        }
        
        Generates predictions for the last N days and evaluates them against ground truth.
        """
        import logging
        logger = logging.getLogger(__name__)
        
        req = request.get_json(force=True) if request.is_json else {}
        days = int(req.get("days", 10))
        use_gru = bool(req.get("use_gru", False))
        
        if days < 1 or days > 30:
            return {"error": "days must be between 1 and 30"}, 400
        
        try:
            # Import and run retrospective evaluation
            from backend.scripts.retrospective_evaluation import run_retrospective_evaluation
            
            logger.info(f"Starting retrospective evaluation: days={days}, use_gru={use_gru}")
            
            # Run in a thread to avoid blocking
            import threading
            thread = threading.Thread(
                target=run_retrospective_evaluation,
                args=(days, use_gru),
                daemon=True
            )
            thread.start()
            
            return {
                "status": "started",
                "message": f"Retrospective evaluation started for last {days} days",
                "days": days,
                "use_gru": use_gru
            }, 202
            
        except Exception as e:
            logger.error(f"Error starting retrospective evaluation: {e}", exc_info=True)
            return {
                "status": "error",
                "message": str(e)
            }, 500




