# backend/services/scheduler.py
"""
Scheduled retraining service using APScheduler.
Handles periodic model retraining and updates.
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from backend.api.db import get_db
from backend.models.adaptive_learning import RollingWindowTrainer
from backend.models.model_manager import ModelManager

logger = logging.getLogger(__name__)


class ModelRetrainingScheduler:
    """Manages scheduled model retraining."""
    
    def __init__(self):
        """Initialize scheduler."""
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        self.db = get_db()
        self.hist_collection = self.db.get_collection("btc_historical")
        self.model_manager = ModelManager()
        self.is_running = False
    
    def schedule_daily_retraining(
        self,
        hour: int = 2,
        minute: int = 0,
        model_types: Optional[list] = None
    ):
        """
        Schedule daily retraining job.
        
        Args:
            hour: Hour of day to run (0-23)
            minute: Minute of hour to run (0-59)
            model_types: List of model types to retrain (default: all)
        """
        if model_types is None:
            model_types = ["moving_average", "arima", "gru"]
        
        def retrain_models():
            logger.info(f"Starting scheduled retraining at {datetime.utcnow()}")
            try:
                self.retrain_all_models(model_types=model_types)
                logger.info("Scheduled retraining completed successfully")
            except Exception as e:
                logger.error(f"Scheduled retraining failed: {e}", exc_info=True)
        
        # Schedule using cron trigger
        trigger = CronTrigger(hour=hour, minute=minute)
        self.scheduler.add_job(
            retrain_models,
            trigger=trigger,
            id="daily_retraining",
            replace_existing=True
        )
        
        logger.info(f"Scheduled daily retraining at {hour:02d}:{minute:02d} UTC")
    
    def schedule_hourly_check(
        self,
        interval_hours: int = 1
    ):
        """
        Schedule periodic check for new data and retraining if needed.
        
        Args:
            interval_hours: How often to check (in hours)
        """
        def check_and_retrain():
            logger.info(f"Checking for new data at {datetime.utcnow()}")
            try:
                if self.should_retrain():
                    logger.info("New data detected, triggering retraining")
                    self.retrain_all_models()
                else:
                    logger.debug("No new data, skipping retraining")
            except Exception as e:
                logger.error(f"Check and retrain failed: {e}", exc_info=True)
        
        trigger = IntervalTrigger(hours=interval_hours)
        self.scheduler.add_job(
            check_and_retrain,
            trigger=trigger,
            id="hourly_check",
            replace_existing=True
        )
        
        logger.info(f"Scheduled hourly check every {interval_hours} hour(s)")
    
    def should_retrain(self, days_since_last: int = 1) -> bool:
        """
        Check if models should be retrained based on new data.
        
        Args:
            days_since_last: Consider retraining if data is newer than this many days
            
        Returns:
            True if retraining is recommended
        """
        # Get latest historical data
        # Use capital letter field name (Date) as stored by ingestion
        latest_doc = self.hist_collection.find_one(
            {},
            sort=[("Date", -1)]
        )
        
        if not latest_doc:
            return False
        
        # Support both capital and lowercase for compatibility
        latest_date = latest_doc.get("Date") or latest_doc.get("date")
        if isinstance(latest_date, str):
            try:
                latest_date = datetime.fromisoformat(latest_date.replace("Z", ""))
            except Exception:
                return False
        
        # Get latest model versions
        for model_type in ["moving_average", "arima", "gru"]:
            latest_model = self.model_manager.get_latest_model(model_type)
            if not latest_model:
                return True  # No model exists, should train
            
            model_date = latest_model.get("training_date")
            if isinstance(model_date, str):
                try:
                    model_date = datetime.fromisoformat(model_date.replace("Z", ""))
                except Exception:
                    continue
            
            if isinstance(model_date, datetime) and isinstance(latest_date, datetime):
                days_diff = (latest_date - model_date).days
                if days_diff >= days_since_last:
                    return True
        
        return False
    
    def retrain_all_models(
        self,
        model_types: Optional[list] = None,
        window_days: int = 90
    ):
        """
        Retrain all specified models using rolling window.
        
        Args:
            model_types: List of model types to retrain (default: all)
            window_days: Rolling window size in days
        """
        if model_types is None:
            model_types = ["moving_average", "arima", "gru"]
        
        # Fetch historical data
        cutoff_date = datetime.utcnow()
        start_date = cutoff_date - timedelta(days=window_days + 10)  # Extra buffer
        
        # Use capital letter field name (Date) as stored by ingestion
        data = list(self.hist_collection.find({
            "Date": {
                "$gte": start_date.strftime("%Y-%m-%d"),
                "$lte": cutoff_date.strftime("%Y-%m-%d")
            }
        }).sort("Date", 1))
        
        if len(data) < 10:
            logger.warning(f"Not enough data for retraining: {len(data)} records")
            return
        
        # Extract series and dates
        # Support both capital and lowercase for compatibility
        series = [d.get("Close") or d.get("close") for d in data if (d.get("Close") or d.get("close")) is not None]
        dates = []
        for d in data:
            date_str = d.get("Date") or d.get("date")
            if isinstance(date_str, str):
                try:
                    dates.append(datetime.fromisoformat(date_str.replace("Z", "")))
                except Exception:
                    continue
        
        if len(series) != len(dates) or len(series) < 10:
            logger.warning(f"Data mismatch or insufficient data for retraining")
            return
        
        import numpy as np
        series = np.array(series)
        
        # Train each model type
        trainer = RollingWindowTrainer(window_days=window_days)
        
        for model_type in model_types:
            try:
                logger.info(f"Retraining {model_type} model...")
                
                # Get model parameters from latest version
                latest_model = self.model_manager.get_latest_model(model_type)
                model_params = latest_model.get("model_params", {}) if latest_model else {}
                
                # Train with rolling window
                trained_model = trainer.train_with_rolling_window(
                    model_type=model_type,
                    series=series,
                    dates=dates,
                    model_params=model_params
                )
                
                # Save as new version
                version_id = self.model_manager.save_model(
                    model=trained_model,
                    model_type=model_type,
                    training_date=cutoff_date,
                    model_params=model_params,
                    additional_metadata={
                        "retraining_method": "scheduled",
                        "window_days": window_days
                    }
                )
                
                # Set as active version
                self.model_manager.set_active_version(version_id)
                
                logger.info(f"Successfully retrained {model_type}, version {version_id}")
                
            except Exception as e:
                logger.error(f"Failed to retrain {model_type}: {e}", exc_info=True)
                continue
    
    def start(self):
        """Start the scheduler."""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("Model retraining scheduler started")
    
    def stop(self):
        """Stop the scheduler."""
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running = False
            logger.info("Model retraining scheduler stopped")
    
    def add_job(
        self,
        func,
        trigger,
        id: str,
        **kwargs
    ):
        """
        Add a custom scheduled job.
        
        Args:
            func: Function to call
            trigger: APScheduler trigger
            id: Unique job ID
            **kwargs: Additional job parameters
        """
        self.scheduler.add_job(func, trigger=trigger, id=id, **kwargs)


# Global scheduler instance
_scheduler_instance: Optional[ModelRetrainingScheduler] = None


def get_scheduler() -> ModelRetrainingScheduler:
    """Get or create global scheduler instance."""
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = ModelRetrainingScheduler()
    return _scheduler_instance


def initialize_scheduler(
    daily_retrain_hour: int = 2,
    daily_retrain_minute: int = 0,
    hourly_check: bool = True
):
    """
    Initialize and configure the global scheduler.
    
    Args:
        daily_retrain_hour: Hour for daily retraining
        daily_retrain_minute: Minute for daily retraining
        hourly_check: Whether to enable hourly data checks
    """
    scheduler = get_scheduler()
    scheduler.schedule_daily_retraining(
        hour=daily_retrain_hour,
        minute=daily_retrain_minute
    )
    
    if hourly_check:
        scheduler.schedule_hourly_check(interval_hours=1)
    
    scheduler.start()
    return scheduler




