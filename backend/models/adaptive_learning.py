# backend/models/adaptive_learning.py
"""
Adaptive learning mechanisms including rolling window training and incremental updates.
"""
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, List, Tuple
from backend.models.moving_average import MovingAverageModel
from backend.models.arima_model import ARIMAModel
try:
    from backend.models.gru_model import GRUForecaster
    GRU_AVAILABLE = True
except ImportError:
    GRU_AVAILABLE = False


class RollingWindowTrainer:
    """Manages rolling window retraining for models."""
    
    def __init__(self, window_days: int = 90, retrain_interval_days: int = 7):
        """
        Initialize rolling window trainer.
        
        Args:
            window_days: Number of days to keep in training window
            retrain_interval_days: How often to retrain (in days)
        """
        self.window_days = window_days
        self.retrain_interval_days = retrain_interval_days
        self.last_retrain_date = None
    
    def should_retrain(self, last_data_date: datetime) -> bool:
        """
        Check if model should be retrained based on interval.
        
        Args:
            last_data_date: Date of most recent data point
            
        Returns:
            True if retraining is needed
        """
        if self.last_retrain_date is None:
            return True
        
        days_since_retrain = (last_data_date - self.last_retrain_date).days
        return days_since_retrain >= self.retrain_interval_days
    
    def get_training_window(self, series: np.ndarray, dates: List[datetime], cutoff_date: Optional[datetime] = None) -> Tuple[np.ndarray, List[datetime]]:
        """
        Extract data within the rolling window.
        
        Args:
            series: Full time series data
            dates: Corresponding dates for the series
            cutoff_date: Latest date to include (default: most recent)
            
        Returns:
            Tuple of (windowed_series, windowed_dates)
        """
        if cutoff_date is None:
            cutoff_date = dates[-1]
        
        # Calculate window start date
        window_start = cutoff_date - timedelta(days=self.window_days)
        
        # Filter data within window
        windowed_data = []
        windowed_dates = []
        
        for i, date in enumerate(dates):
            if date >= window_start and date <= cutoff_date:
                windowed_data.append(series[i])
                windowed_dates.append(date)
        
        return np.array(windowed_data), windowed_dates
    
    def train_with_rolling_window(
        self,
        model_type: str,
        series: np.ndarray,
        dates: List[datetime],
        model_params: Optional[dict] = None
    ):
        """
        Train a model using rolling window data.
        
        Args:
            model_type: Type of model ('moving_average', 'arima', 'gru')
            series: Full time series
            dates: Corresponding dates
            model_params: Model-specific parameters
            
        Returns:
            Trained model instance
        """
        # Get windowed data
        windowed_series, _ = self.get_training_window(series, dates)
        
        if len(windowed_series) < 10:
            raise ValueError(f"Not enough data in rolling window: {len(windowed_series)} points")
        
        # Train appropriate model
        if model_type == "moving_average":
            window = model_params.get("window", 5) if model_params else 5
            model = MovingAverageModel(window=window)
            model.fit(windowed_series)
            
        elif model_type == "arima":
            order = model_params.get("order", (2, 1, 2)) if model_params else (2, 1, 2)
            model = ARIMAModel(order=order)
            model.fit(windowed_series)
            
        elif model_type == "gru":
            if not GRU_AVAILABLE:
                raise ImportError("GRU model not available")
            lookback = model_params.get("lookback", 60) if model_params else 60
            epochs = model_params.get("epochs", 20) if model_params else 20  # Fewer epochs for faster retraining
            model = GRUForecaster(lookback=lookback, epochs=epochs)
            model.fit(windowed_series)
        else:
            raise ValueError(f"Unknown model type: {model_type}")
        
        self.last_retrain_date = dates[-1]
        return model


class IncrementalUpdater:
    """Handles incremental updates for models that support it."""
    
    @staticmethod
    def update_moving_average(model: MovingAverageModel, new_data: np.ndarray) -> MovingAverageModel:
        """
        Update moving average model with new data.
        
        Args:
            model: Existing MovingAverageModel instance
            new_data: New data points to add
            
        Returns:
            Updated model
        """
        if model.history is None:
            raise ValueError("Model must be fitted before incremental update")
        
        # Append new data to history
        model.history = np.append(model.history, new_data)
        return model
    
    @staticmethod
    def update_arima(model: ARIMAModel, new_data: np.ndarray) -> ARIMAModel:
        """
        Update ARIMA model with new data (retrains on all data).
        Note: ARIMA doesn't truly support incremental learning, so we retrain.
        
        Args:
            model: Existing ARIMAModel instance
            new_data: New data points to add
            
        Returns:
            Retrained model
        """
        # ARIMA requires full retraining - extract existing history if available
        # For true incremental updates, we'd need to maintain full history
        # This is a simplified version that retrains
        if hasattr(model, '_full_series'):
            full_series = np.append(model._full_series, new_data)
        else:
            # If we don't have history, we can't update incrementally
            raise ValueError("ARIMA model requires full history for updates - use retraining instead")
        
        # Retrain on updated series
        order = model.order
        updated_model = ARIMAModel(order=order)
        updated_model.fit(full_series)
        updated_model._full_series = full_series  # Store for future updates
        
        return updated_model
    
    @staticmethod
    def fine_tune_gru(
        model: 'GRUForecaster',
        new_data: np.ndarray,
        epochs: int = 5,
        learning_rate: float = 0.0001
    ) -> 'GRUForecaster':
        """
        Fine-tune GRU model on new data (incremental learning).
        
        Args:
            model: Existing GRUForecaster instance
            new_data: New data points for fine-tuning
            epochs: Number of fine-tuning epochs
            learning_rate: Learning rate for fine-tuning (usually smaller)
            
        Returns:
            Fine-tuned model
        """
        if not GRU_AVAILABLE:
            raise ImportError("GRU model not available")
        
        if model.model is None:
            raise ValueError("Model must be fitted before fine-tuning")
        
        # Prepare new data sequences
        # Combine last known sequence with new data
        if model.last_seq_raw is None:
            raise ValueError("Model missing sequence data for fine-tuning")
        
        # Create combined series for fine-tuning
        combined_series = np.append(model.last_seq_raw[-model.lookback:], new_data)
        
        # Scale the new data using existing scaler
        combined_series_2d = combined_series.reshape(-1, 1)
        combined_scaled = model.scaler.transform(combined_series_2d).flatten()
        
        # Prepare sequences
        X_new, y_new = [], []
        for i in range(len(combined_scaled) - model.lookback):
            X_new.append(combined_scaled[i:i+model.lookback])
            y_new.append(combined_scaled[i+model.lookback])
        
        if len(X_new) == 0:
            return model  # Not enough new data for fine-tuning
        
        X_new = np.array(X_new)[..., np.newaxis]
        y_new = np.array(y_new)
        
        # Fine-tune with lower learning rate
        from tensorflow.keras.optimizers import Adam
        model.model.compile(
            optimizer=Adam(learning_rate=learning_rate),
            loss='mse',
            metrics=['mae']
        )
        
        # Train for a few epochs on new data only
        model.model.fit(
            X_new, y_new,
            epochs=epochs,
            batch_size=min(32, len(X_new)),
            verbose=0
        )
        
        # Update last sequences
        model.last_seq_scaled = combined_scaled[-model.lookback:]
        model.last_seq_raw = combined_series[-model.lookback:]
        
        return model


def get_adaptive_trainer(
    strategy: str = "rolling_window",
    **kwargs
):
    """
    Factory function to get adaptive trainer based on strategy.
    
    Args:
        strategy: Training strategy ('rolling_window', 'incremental', 'hybrid')
        **kwargs: Strategy-specific parameters
        
    Returns:
        Trainer instance
    """
    if strategy == "rolling_window":
        return RollingWindowTrainer(
            window_days=kwargs.get("window_days", 90),
            retrain_interval_days=kwargs.get("retrain_interval_days", 7)
        )
    elif strategy == "incremental":
        return IncrementalUpdater()
    else:
        raise ValueError(f"Unknown training strategy: {strategy}")

