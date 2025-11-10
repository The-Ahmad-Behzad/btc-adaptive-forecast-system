# backend/models/base_model.py
from abc import ABC, abstractmethod
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
import numpy as np
from datetime import datetime
from typing import Optional, Dict, Any


class BaseModel(ABC):
    """Abstract base forecaster defining common API."""

    @abstractmethod
    def fit(self, series):
        """Train or fit model on given time series"""
        pass

    @abstractmethod
    def predict(self, steps):
        """Forecast given number of future steps"""
        pass

    def evaluate(self, true, pred):
        """Return RMSE, MAE, MAPE"""
        rmse = root_mean_squared_error(true, pred)
        mae = mean_absolute_error(true, pred)
        mape = np.mean(np.abs((true - pred) / true)) * 100
        return {"rmse": rmse, "mae": mae, "mape": mape}
    
    def get_model_type(self) -> str:
        """
        Return the model type identifier.
        Should be overridden by subclasses.
        """
        return self.__class__.__name__.lower().replace("model", "").replace("forecaster", "")
    
    def get_model_params(self) -> Dict[str, Any]:
        """
        Return dictionary of model parameters.
        Should be overridden by subclasses to return relevant parameters.
        """
        return {}
    
    def save_version(
        self,
        performance_metrics: Optional[Dict[str, float]] = None,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Save this model as a new version.
        
        Args:
            performance_metrics: Dictionary of performance metrics
            additional_metadata: Any additional metadata
            
        Returns:
            version_id: Unique version identifier
        """
        from backend.models.model_manager import ModelManager
        
        manager = ModelManager()
        model_params = self.get_model_params()
        
        return manager.save_model(
            model=self,
            model_type=self.get_model_type(),
            training_date=datetime.utcnow(),
            performance_metrics=performance_metrics,
            model_params=model_params,
            additional_metadata=additional_metadata
        )

