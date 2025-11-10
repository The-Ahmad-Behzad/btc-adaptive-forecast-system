# backend/services/logger.py
"""
Structured logging service for training events, evaluations, and portfolio actions.
Stores logs in MongoDB for monitoring and analysis.
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum

from backend.api.db import get_db


class LogLevel(Enum):
    """Log level enumeration."""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    DEBUG = "DEBUG"


class SystemLogger:
    """Structured logger that stores logs in MongoDB."""
    
    def __init__(self):
        """Initialize system logger."""
        self.db = get_db()
        self.logs_collection = self.db.get_collection("system_logs")
        
        # Also configure standard Python logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.python_logger = logging.getLogger("system")
    
    def log(
        self,
        event_type: str,
        message: str,
        level: LogLevel = LogLevel.INFO,
        metadata: Optional[Dict[str, Any]] = None,
        component: Optional[str] = None
    ):
        """
        Log an event with structured metadata.
        
        Args:
            event_type: Type of event (e.g., 'model_training', 'evaluation', 'portfolio_trade')
            message: Human-readable message
            level: Log level
            metadata: Additional structured data
            component: Component that generated the log (e.g., 'scheduler', 'evaluator')
        """
        log_doc = {
            "timestamp": datetime.utcnow(),
            "event_type": event_type,
            "message": message,
            "level": level.value,
            "component": component or "unknown",
            "metadata": metadata or {}
        }
        
        # Store in MongoDB
        try:
            self.logs_collection.insert_one(log_doc)
        except Exception as e:
            # Fallback to Python logging if MongoDB fails
            self.python_logger.error(f"Failed to store log in MongoDB: {e}")
        
        # Also log to standard Python logger
        log_method = getattr(self.python_logger, level.value.lower(), self.python_logger.info)
        log_method(f"[{component or 'system'}] {event_type}: {message}")
    
    def log_training_event(
        self,
        model_type: str,
        model_version: str,
        training_duration: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log a model training event.
        
        Args:
            model_type: Type of model trained
            model_version: Version ID of trained model
            training_duration: Training duration in seconds
            metadata: Additional metadata
        """
        self.log(
            event_type="model_training",
            message=f"Trained {model_type} model, version {model_version}",
            level=LogLevel.INFO,
            component="training",
            metadata={
                "model_type": model_type,
                "model_version": model_version,
                "training_duration_seconds": training_duration,
                **(metadata or {})
            }
        )
    
    def log_evaluation_event(
        self,
        prediction_id: str,
        model_type: str,
        metrics: Dict[str, float],
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log an evaluation event.
        
        Args:
            prediction_id: ID of evaluated prediction
            model_type: Type of model evaluated
            metrics: Evaluation metrics (RMSE, MAE, MAPE)
            metadata: Additional metadata
        """
        self.log(
            event_type="evaluation",
            message=f"Evaluated {model_type} prediction {prediction_id}: RMSE={metrics.get('rmse', 0):.2f}",
            level=LogLevel.INFO,
            component="evaluator",
            metadata={
                "prediction_id": prediction_id,
                "model_type": model_type,
                "metrics": metrics,
                **(metadata or {})
            }
        )
    
    def log_portfolio_event(
        self,
        action: str,
        amount: Optional[float] = None,
        price: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Log a portfolio trading event.
        
        Args:
            action: Trading action ('buy', 'sell', 'hold')
            amount: Amount of BTC traded
            price: Price at which trade executed
            metadata: Additional metadata
        """
        self.log(
            event_type="portfolio_trade",
            message=f"Portfolio {action}: {amount} BTC @ ${price:.2f}" if amount and price else f"Portfolio {action}",
            level=LogLevel.INFO,
            component="portfolio",
            metadata={
                "action": action,
                "amount": amount,
                "price": price,
                **(metadata or {})
            }
        )
    
    def get_recent_logs(
        self,
        event_type: Optional[str] = None,
        component: Optional[str] = None,
        level: Optional[LogLevel] = None,
        limit: int = 100
    ):
        """
        Retrieve recent logs.
        
        Args:
            event_type: Filter by event type
            component: Filter by component
            level: Filter by log level
            limit: Maximum number of results
            
        Returns:
            List of log documents
        """
        query = {}
        if event_type:
            query["event_type"] = event_type
        if component:
            query["component"] = component
        if level:
            query["level"] = level.value
        
        logs = list(
            self.logs_collection.find(query)
            .sort("timestamp", -1)
            .limit(limit)
        )
        
        # Convert ObjectId and datetime
        for log in logs:
            log["_id"] = str(log["_id"])
            if isinstance(log.get("timestamp"), datetime):
                log["timestamp"] = log["timestamp"].isoformat()
        
        return logs


# Global logger instance
_logger_instance: Optional[SystemLogger] = None


def get_logger() -> SystemLogger:
    """Get or create global logger instance."""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = SystemLogger()
    return _logger_instance




