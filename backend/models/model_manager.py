# backend/models/model_manager.py
"""
Model versioning system for tracking and managing model checkpoints.
Handles saving/loading models, storing metadata in MongoDB, and file system storage.
"""
import os
import json
import pickle
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, List, Any
import numpy as np
from backend.api.db import get_db


class ModelManager:
    """Manages model versioning, checkpoints, and metadata."""
    
    def __init__(self, checkpoint_base_dir: str = "backend/models/checkpoints"):
        """
        Initialize ModelManager.
        
        Args:
            checkpoint_base_dir: Base directory for storing model checkpoints
        """
        self.checkpoint_base_dir = Path(checkpoint_base_dir)
        self.checkpoint_base_dir.mkdir(parents=True, exist_ok=True)
        self.db = get_db()
        self.collection = self.db.get_collection("model_versions")
    
    def _get_checkpoint_path(self, model_type: str, version_id: str) -> Path:
        """Get full path for a model checkpoint."""
        return self.checkpoint_base_dir / model_type / version_id
    
    def _generate_version_id(self) -> str:
        """Generate unique version ID based on timestamp."""
        return datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    
    def save_model(
        self,
        model: Any,
        model_type: str,
        training_date: datetime,
        performance_metrics: Optional[Dict[str, float]] = None,
        model_params: Optional[Dict[str, Any]] = None,
        additional_metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Save a model checkpoint and metadata.
        
        Args:
            model: Model object to save
            model_type: Type of model (e.g., 'gru', 'arima', 'moving_average')
            training_date: Date when model was trained
            performance_metrics: Dictionary of performance metrics (e.g., {'rmse': 1.2, 'mae': 0.8})
            model_params: Dictionary of model parameters used during training
            additional_metadata: Any additional metadata to store
            
        Returns:
            version_id: Unique identifier for this model version
        """
        version_id = self._generate_version_id()
        checkpoint_path = self._get_checkpoint_path(model_type, version_id)
        checkpoint_path.mkdir(parents=True, exist_ok=True)
        
        # Save model using pickle (works for most models)
        model_file = checkpoint_path / "model.pkl"
        try:
            with open(model_file, 'wb') as f:
                pickle.dump(model, f)
        except Exception as e:
            # For TensorFlow/Keras models, try alternative save methods
            if hasattr(model, 'save_weights'):
                # GRU model - save weights and scaler separately
                weights_file = checkpoint_path / "model_weights.h5"
                model.model.save_weights(str(weights_file))
                
                # Save scaler and other attributes
                model_meta = {
                    'scaler': model.scaler,
                    'last_seq_scaled': model.last_seq_scaled,
                    'last_seq_raw': model.last_seq_raw,
                    'lookback': model.lookback,
                    'epochs': model.epochs,
                    'model_config': model.model.get_config() if hasattr(model.model, 'get_config') else None
                }
                with open(checkpoint_path / "model_meta.pkl", 'wb') as f:
                    pickle.dump(model_meta, f)
            else:
                raise ValueError(f"Unable to save model of type {type(model)}: {e}")
        
        # Prepare metadata document
        metadata = {
            "version_id": version_id,
            "model_type": model_type,
            "training_date": training_date,
            "checkpoint_path": str(checkpoint_path),
            "performance_metrics": performance_metrics or {},
            "model_params": model_params or {},
            "created_at": datetime.utcnow(),
            "is_active": False,  # New versions are inactive by default
        }
        
        if additional_metadata:
            metadata.update(additional_metadata)
        
        # Save metadata to MongoDB
        self.collection.insert_one(metadata)
        
        return version_id
    
    def load_model(self, version_id: str):
        """
        Load a model checkpoint by version ID.
        
        Args:
            version_id: Version ID of the model to load
            
        Returns:
            Tuple of (model, metadata)
        """
        # Fetch metadata from MongoDB
        metadata = self.collection.find_one({"version_id": version_id})
        if not metadata:
            raise ValueError(f"Model version {version_id} not found")
        
        checkpoint_path = Path(metadata["checkpoint_path"])
        model_type = metadata["model_type"]
        
        # Load model based on type
        model_file = checkpoint_path / "model.pkl"
        
        if model_file.exists():
            # Standard pickle load
            with open(model_file, 'rb') as f:
                model = pickle.load(f)
        else:
            # TensorFlow/Keras model - reconstruct from weights
            if model_type == 'gru':
                from backend.models.gru_model import GRUForecaster
                
                # Load metadata
                with open(checkpoint_path / "model_meta.pkl", 'rb') as f:
                    model_meta = pickle.load(f)
                
                # Reconstruct model architecture
                model = GRUForecaster(
                    lookback=model_meta['lookback'],
                    epochs=model_meta['epochs']
                )
                
                # Rebuild model architecture
                import tensorflow as tf
                from tensorflow.keras.models import Sequential
                from tensorflow.keras.layers import GRU, Dense, Dropout
                from tensorflow.keras.optimizers import Adam
                
                config = model_meta.get('model_config')
                if config:
                    model.model = Sequential.from_config(config)
                else:
                    # Default architecture if config not available
                    model.model = Sequential([
                        GRU(128, return_sequences=True, input_shape=(model_meta['lookback'], 1)),
                        Dropout(0.2),
                        GRU(64, return_sequences=False),
                        Dropout(0.2),
                        Dense(32, activation='relu'),
                        Dense(1)
                    ])
                
                model.model.compile(optimizer=Adam(learning_rate=0.001), loss='mse', metrics=['mae'])
                
                # Load weights
                weights_file = checkpoint_path / "model_weights.h5"
                if weights_file.exists():
                    model.model.load_weights(str(weights_file))
                
                # Restore scaler and sequences
                model.scaler = model_meta['scaler']
                model.last_seq_scaled = model_meta['last_seq_scaled']
                model.last_seq_raw = model_meta['last_seq_raw']
            else:
                raise ValueError(f"Cannot load model type {model_type} - checkpoint files missing")
        
        return model, metadata
    
    def get_latest_model(self, model_type: str, active_only: bool = False) -> Optional[Dict[str, Any]]:
        """
        Get the latest model version metadata for a given model type.
        
        Args:
            model_type: Type of model to retrieve
            active_only: If True, only return active models
            
        Returns:
            Metadata dictionary or None if no model found
        """
        query = {"model_type": model_type}
        if active_only:
            query["is_active"] = True
        
        result = self.collection.find_one(
            query,
            sort=[("training_date", -1)]
        )
        return result
    
    def list_models(self, model_type: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        List all model versions.
        
        Args:
            model_type: Filter by model type (optional)
            limit: Maximum number of results
            
        Returns:
            List of metadata dictionaries
        """
        query = {}
        if model_type:
            query["model_type"] = model_type
        
        cursor = self.collection.find(query).sort("training_date", -1).limit(limit)
        return list(cursor)
    
    def set_active_version(self, version_id: str) -> bool:
        """
        Set a model version as active (deactivates others of the same type).
        
        Args:
            version_id: Version ID to activate
            
        Returns:
            True if successful, False if version not found
        """
        metadata = self.collection.find_one({"version_id": version_id})
        if not metadata:
            return False
        
        model_type = metadata["model_type"]
        
        # Deactivate all models of this type
        self.collection.update_many(
            {"model_type": model_type},
            {"$set": {"is_active": False}}
        )
        
        # Activate this version
        self.collection.update_one(
            {"version_id": version_id},
            {"$set": {"is_active": True, "activated_at": datetime.utcnow()}}
        )
        
        return True
    
    def update_model_metrics(self, version_id: str, metrics: Dict[str, float]) -> bool:
        """
        Update performance metrics for a model version.
        
        Args:
            version_id: Version ID
            metrics: Dictionary of metrics to update
            
        Returns:
            True if successful, False if version not found
        """
        result = self.collection.update_one(
            {"version_id": version_id},
            {
                "$set": {
                    "performance_metrics": metrics,
                    "metrics_updated_at": datetime.utcnow()
                }
            }
        )
        return result.modified_count > 0
    
    def delete_model(self, version_id: str) -> bool:
        """
        Delete a model version (both files and metadata).
        
        Args:
            version_id: Version ID to delete
            
        Returns:
            True if successful, False if version not found
        """
        metadata = self.collection.find_one({"version_id": version_id})
        if not metadata:
            return False
        
        # Delete files
        checkpoint_path = Path(metadata["checkpoint_path"])
        if checkpoint_path.exists():
            import shutil
            shutil.rmtree(checkpoint_path)
        
        # Delete metadata
        self.collection.delete_one({"version_id": version_id})
        
        return True

