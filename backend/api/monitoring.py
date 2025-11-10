# backend/api/monitoring.py
"""
API endpoints for monitoring dashboard.
Provides metrics over time, model performance comparisons, and recent errors.
"""
from flask_restful import Resource
from flask import request
from datetime import datetime, timedelta
from typing import Optional

from backend.api.db import get_db
from backend.services.evaluator import PredictionEvaluator
from backend.services.logger import get_logger, LogLevel
from backend.models.model_manager import ModelManager


class MonitoringMetrics(Resource):
    """API endpoint for metrics over time."""
    
    def get(self):
        """
        GET /api/monitoring/metrics?days_back=30&model_type=arima
        
        Returns metrics over time for visualization.
        """
        days_back = int(request.args.get("days_back", 30))
        model_type = request.args.get("model_type")
        
        db = get_db()
        eval_collection = db.get_collection("evaluation_metrics")
        
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        query = {"timestamp": {"$gte": cutoff_date}}
        if model_type:
            query["model_type"] = model_type
        
        evaluations = list(
            eval_collection.find(query)
            .sort("timestamp", 1)
        )
        
        # Aggregate by day for time series
        # Use prediction_date if available (more accurate), otherwise use timestamp
        daily_metrics = {}
        for eval_doc in evaluations:
            # Prefer prediction_date as it represents when the forecast was for
            date_source = eval_doc.get("prediction_date") or eval_doc.get("timestamp")
            
            if isinstance(date_source, str):
                try:
                    if "T" in date_source or "Z" in date_source:
                        date_obj = datetime.fromisoformat(date_source.replace("Z", "+00:00"))
                    else:
                        date_obj = datetime.strptime(date_source, "%Y-%m-%d")
                except Exception:
                    # Fallback to timestamp
                    timestamp = eval_doc.get("timestamp")
                    if isinstance(timestamp, str):
                        date_obj = datetime.fromisoformat(timestamp.replace("Z", ""))
                    else:
                        date_obj = timestamp if isinstance(timestamp, datetime) else datetime.utcnow()
            elif isinstance(date_source, datetime):
                date_obj = date_source
            else:
                # Fallback
                timestamp = eval_doc.get("timestamp")
                if isinstance(timestamp, str):
                    date_obj = datetime.fromisoformat(timestamp.replace("Z", ""))
                else:
                    date_obj = timestamp if isinstance(timestamp, datetime) else datetime.utcnow()
            
            date_key = date_obj.date().isoformat()
            if date_key not in daily_metrics:
                daily_metrics[date_key] = {
                    "date": date_key,
                    "rmse_values": [],
                    "mae_values": [],
                    "mape_values": [],
                    "count": 0
                }
            
            daily_metrics[date_key]["rmse_values"].append(eval_doc.get("rmse", 0))
            daily_metrics[date_key]["mae_values"].append(eval_doc.get("mae", 0))
            daily_metrics[date_key]["mape_values"].append(eval_doc.get("mape", 0))
            daily_metrics[date_key]["count"] += 1
        
        # Calculate daily averages
        metrics_series = []
        for date_key in sorted(daily_metrics.keys()):
            day_data = daily_metrics[date_key]
            import numpy as np
            metrics_series.append({
                "date": date_key,
                "rmse": float(np.mean(day_data["rmse_values"])),
                "mae": float(np.mean(day_data["mae_values"])),
                "mape": float(np.mean(day_data["mape_values"])),
                "evaluation_count": day_data["count"]
            })
        
        return {
            "model_type": model_type or "all",
            "days_back": days_back,
            "metrics": metrics_series
        }, 200


class ModelPerformanceComparison(Resource):
    """API endpoint for comparing model versions."""
    
    def get(self):
        """
        GET /api/monitoring/model-performance?days_back=30
        
        Returns performance comparison across different model types and versions.
        """
        days_back = int(request.args.get("days_back", 30))
        
        evaluator = PredictionEvaluator()
        model_manager = ModelManager()
        
        # Get performance for each model type
        model_types = ["moving_average", "arima", "gru", "ensemble"]
        performance_summary = {}
        
        for model_type in model_types:
            summary = evaluator.get_model_performance_summary(
                model_type=model_type,
                days_back=days_back
            )
            performance_summary[model_type] = summary
            
            # Get latest model versions
            latest_model = model_manager.get_latest_model(model_type, active_only=True)
            if latest_model:
                performance_summary[model_type]["latest_version"] = {
                    "version_id": latest_model.get("version_id"),
                    "training_date": latest_model.get("training_date").isoformat() if isinstance(latest_model.get("training_date"), datetime) else latest_model.get("training_date"),
                    "performance_metrics": latest_model.get("performance_metrics", {})
                }
        
        return {
            "days_back": days_back,
            "performance": performance_summary
        }, 200


class RecentErrors(Resource):
    """API endpoint for recent prediction errors."""
    
    def get(self):
        """
        GET /api/monitoring/recent-errors?limit=20&model_type=arima
        
        Returns recent prediction errors with details.
        """
        limit = int(request.args.get("limit", 20))
        model_type = request.args.get("model_type")
        
        db = get_db()
        eval_collection = db.get_collection("evaluation_metrics")
        
        query = {}
        if model_type:
            query["model_type"] = model_type
        
        errors = list(
            eval_collection.find(query)
            .sort("timestamp", -1)
            .limit(limit)
        )
        
        # Format for response
        error_list = []
        for err in errors:
            error_list.append({
                "timestamp": err.get("timestamp").isoformat() if isinstance(err.get("timestamp"), datetime) else err.get("timestamp"),
                "model_type": err.get("model_type"),
                "model_version": err.get("model_version"),
                "rmse": err.get("rmse"),
                "mae": err.get("mae"),
                "mape": err.get("mape"),
                "num_points": err.get("num_evaluated_points")
            })
        
        return {
            "count": len(error_list),
            "errors": error_list
        }, 200


class SystemLogs(Resource):
    """API endpoint for system logs."""
    
    def get(self):
        """
        GET /api/monitoring/logs?event_type=model_training&limit=50
        
        Returns system logs for monitoring.
        """
        event_type = request.args.get("event_type")
        component = request.args.get("component")
        level_str = request.args.get("level")
        limit = int(request.args.get("limit", 50))
        
        logger = get_logger()
        
        level = None
        if level_str:
            try:
                level = LogLevel[level_str.upper()]
            except KeyError:
                pass
        
        logs = logger.get_recent_logs(
            event_type=event_type,
            component=component,
            level=level,
            limit=limit
        )
        
        return {
            "count": len(logs),
            "logs": logs
        }, 200


class MonitoringSummary(Resource):
    """API endpoint for overall monitoring summary."""
    
    def get(self):
        """
        GET /api/monitoring/summary
        
        Returns overall system health and metrics summary.
        """
        evaluator = PredictionEvaluator()
        db = get_db()
        
        # Get pending evaluations count
        pending = evaluator.find_unmatched_predictions(days_back=7)
        pending_count = len(pending)
        
        # Get recent performance
        recent_performance = evaluator.get_model_performance_summary(days_back=7)
        
        # Get model version counts
        model_manager = ModelManager()
        model_counts = {}
        for model_type in ["moving_average", "arima", "gru"]:
            models = model_manager.list_models(model_type=model_type, limit=1000)
            model_counts[model_type] = len(models)
        
        # Get recent log counts
        logger = get_logger()
        recent_logs = logger.get_recent_logs(limit=1000)
        error_logs = [log for log in recent_logs if log.get("level") == "ERROR"]
        warning_logs = [log for log in recent_logs if log.get("level") == "WARNING"]
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "pending_evaluations": pending_count,
            "recent_performance": recent_performance,
            "model_versions": model_counts,
            "recent_errors": len(error_logs),
            "recent_warnings": len(warning_logs),
            "system_status": "healthy" if len(error_logs) < 10 else "degraded"
        }, 200




