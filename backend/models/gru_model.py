# backend/models/gru_model.py
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import GRU, Dense, Dropout
    from tensorflow.keras.optimizers import Adam
    from tensorflow.keras.callbacks import EarlyStopping
    from sklearn.preprocessing import MinMaxScaler
    import numpy as np
    from .base_model import BaseModel
except ImportError:
    raise ImportError("TensorFlow not available for GRUForecaster")

class GRUForecaster(BaseModel):
    def __init__(self, lookback=60, epochs=50):
        """
        GRU-based time series forecaster with proper normalization.
        
        Args:
            lookback: Number of previous time steps to use as input (default: 60)
            epochs: Maximum number of training epochs (default: 50)
        """
        self.lookback = lookback
        self.epochs = epochs
        self.model = None
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.last_seq_scaled = None
        self.last_seq_raw = None

    def _prepare_data(self, series_scaled):
        """Create sequences for training from scaled time series."""
        X, y = [], []
        for i in range(len(series_scaled) - self.lookback):
            X.append(series_scaled[i:i+self.lookback])
            y.append(series_scaled[i+self.lookback])
        return np.array(X)[..., np.newaxis], np.array(y)

    def fit(self, series):
        """
        Train the GRU model on the provided time series.
        
        Args:
            series: 1D array of time series values
        """
        # Convert to numpy array and handle NaN/inf values
        series = np.array(series, dtype=np.float32)
        if np.any(np.isnan(series)) or np.any(np.isinf(series)):
            # Replace NaN/Inf with forward fill
            mask = np.isnan(series) | np.isinf(series)
            series[mask] = np.interp(np.where(mask)[0], 
                                      np.where(~mask)[0], 
                                      series[~mask])
        
        # Check minimum data requirements
        if len(series) < self.lookback + 1:
            raise ValueError(f"Series must have at least {self.lookback + 1} points, got {len(series)}")
        
        # Normalize the data
        series_2d = series.reshape(-1, 1)
        series_scaled = self.scaler.fit_transform(series_2d).flatten()
        
        # Prepare training data
        X, y = self._prepare_data(series_scaled)
        
        if len(X) == 0:
            raise ValueError("Not enough data to create training sequences")
        
        # Build improved model architecture
        self.model = Sequential([
            GRU(128, return_sequences=True, input_shape=(self.lookback, 1)),
            Dropout(0.2),
            GRU(64, return_sequences=False),
            Dropout(0.2),
            Dense(32, activation='relu'),
            Dense(1)
        ])
        
        # Compile with better learning rate
        self.model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='mse',
            metrics=['mae']
        )
        
        # Add early stopping to prevent overfitting
        early_stop = EarlyStopping(
            monitor='val_loss',
            patience=10,
            restore_best_weights=True,
            verbose=0
        )
        
        # Train with validation split
        self.model.fit(
            X, y,
            epochs=self.epochs,
            validation_split=0.2,
            batch_size=32,
            callbacks=[early_stop],
            verbose=0
        )
        
        # Store the last sequence (scaled) for prediction
        self.last_seq_scaled = series_scaled[-self.lookback:]
        self.last_seq_raw = series[-self.lookback:]
        
        return self

    def predict(self, steps=1):
        """
        Generate multi-step forecasts.
        
        Args:
            steps: Number of future steps to predict
            
        Returns:
            Array of predictions in original scale
        """
        if self.model is None:
            raise ValueError("Model must be fitted before prediction")
        
        if self.last_seq_scaled is None:
            raise ValueError("Model not properly fitted - missing last sequence")
        
        # Start with the last known sequence (scaled)
        seq_scaled = np.array(self.last_seq_scaled.copy(), dtype=np.float32)
        preds_scaled = []
        
        # Generate predictions step by step
        for _ in range(steps):
            # Reshape for model input: (batch_size, lookback, features)
            x = seq_scaled[-self.lookback:].reshape(1, self.lookback, 1)
            
            # Predict next value (still in scaled space)
            pred_scaled = self.model.predict(x, verbose=0)[0, 0]
            preds_scaled.append(pred_scaled)
            
            # Update sequence: append prediction and maintain lookback window
            seq_scaled = np.append(seq_scaled, pred_scaled)
        
        # Inverse transform predictions back to original scale
        preds_scaled_2d = np.array(preds_scaled).reshape(-1, 1)
        preds_raw = self.scaler.inverse_transform(preds_scaled_2d).flatten()
        
        # Ensure predictions are positive (prices can't be negative)
        preds_raw = np.maximum(preds_raw, 0)
        
        return preds_raw
    
    def get_model_params(self):
        """Return model parameters."""
        return {
            "lookback": self.lookback,
            "epochs": self.epochs
        }
    
    def fine_tune(self, new_series, epochs=5, learning_rate=0.0001):
        """
        Fine-tune the model on new data (incremental learning).
        
        Args:
            new_series: New data points to fine-tune on
            epochs: Number of fine-tuning epochs
            learning_rate: Learning rate for fine-tuning (usually smaller than initial training)
            
        Returns:
            Self for method chaining
        """
        if self.model is None:
            raise ValueError("Model must be fitted before fine-tuning")
        
        if self.last_seq_raw is None:
            raise ValueError("Model missing sequence data for fine-tuning")
        
        new_series = np.array(new_series, dtype=np.float32)
        
        # Combine last known sequence with new data
        combined_series = np.append(self.last_seq_raw[-self.lookback:], new_series)
        
        # Scale using existing scaler
        combined_series_2d = combined_series.reshape(-1, 1)
        combined_scaled = self.scaler.transform(combined_series_2d).flatten()
        
        # Prepare sequences for fine-tuning
        X_new, y_new = [], []
        for i in range(len(combined_scaled) - self.lookback):
            X_new.append(combined_scaled[i:i+self.lookback])
            y_new.append(combined_scaled[i+self.lookback])
        
        if len(X_new) == 0:
            return self  # Not enough new data
        
        X_new = np.array(X_new)[..., np.newaxis]
        y_new = np.array(y_new)
        
        # Recompile with lower learning rate for fine-tuning
        self.model.compile(
            optimizer=Adam(learning_rate=learning_rate),
            loss='mse',
            metrics=['mae']
        )
        
        # Fine-tune on new data only
        self.model.fit(
            X_new, y_new,
            epochs=epochs,
            batch_size=min(32, len(X_new)),
            verbose=0
        )
        
        # Update last sequences
        self.last_seq_scaled = combined_scaled[-self.lookback:]
        self.last_seq_raw = combined_series[-self.lookback:]
        
        return self

