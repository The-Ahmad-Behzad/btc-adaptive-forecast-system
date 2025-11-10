# backend/strategies/model_strategy.py
"""
Model-based trading strategies that use model predictions and confidence.
"""
from typing import Dict, Optional
import numpy as np
from backend.api.db import get_db
from backend.services.evaluator import PredictionEvaluator


class ModelStrategy:
    """Trading strategy based on model predictions with confidence weighting."""
    
    def __init__(
        self,
        confidence_threshold: float = 0.7,
        min_prediction_change: float = 0.03,
        risk_aversion: float = 0.5
    ):
        """
        Initialize model-based strategy.
        
        Args:
            confidence_threshold: Minimum confidence (based on recent model performance) to trade
            min_prediction_change: Minimum predicted price change to trigger trade
            risk_aversion: Risk aversion factor (0-1, higher = more conservative)
        """
        self.confidence_threshold = confidence_threshold
        self.min_prediction_change = min_prediction_change
        self.risk_aversion = risk_aversion
        self.evaluator = PredictionEvaluator()
        self.db = get_db()
    
    def _get_model_confidence(self, model_type: str = "ensemble") -> float:
        """
        Calculate model confidence based on recent performance.
        
        Args:
            model_type: Type of model to evaluate
            
        Returns:
            Confidence score (0-1, higher = more confident)
        """
        # Get recent performance
        summary = self.evaluator.get_model_performance_summary(
            model_type=model_type,
            days_back=7
        )
        
        if summary["count"] == 0:
            return 0.5  # Default medium confidence
        
        # Lower RMSE = higher confidence
        avg_rmse = summary.get("avg_rmse", 1000.0)
        
        # Normalize RMSE to confidence (assuming RMSE in typical range 0-1000)
        # Lower RMSE should give higher confidence
        if avg_rmse > 1000:
            confidence = 0.1
        elif avg_rmse > 500:
            confidence = 0.3
        elif avg_rmse > 100:
            confidence = 0.5
        elif avg_rmse > 50:
            confidence = 0.7
        else:
            confidence = 0.9
        
        return confidence
    
    def decide(
        self,
        current_price: float,
        predicted_prices: Dict[str, float],
        portfolio_cash: float,
        portfolio_btc: float
    ) -> Dict[str, any]:
        """
        Make trading decision based on model predictions and confidence.
        
        Args:
            current_price: Current BTC price
            predicted_prices: Dictionary of predictions by model type (e.g., {'ensemble': 51000, 'arima': 50500})
            portfolio_cash: Available cash
            portfolio_btc: Current BTC holdings
            
        Returns:
            Dictionary with 'action' and optional 'amount'
        """
        # Use ensemble prediction if available, otherwise use first available
        predicted_price = predicted_prices.get("ensemble") or list(predicted_prices.values())[0] if predicted_prices else None
        
        if predicted_price is None:
            return {"action": "hold", "reason": "no_predictions"}
        
        # Calculate predicted change
        predicted_change = (predicted_price - current_price) / current_price
        
        # Get model confidence
        confidence = self._get_model_confidence()
        
        # Adjust confidence by risk aversion
        effective_confidence = confidence * (1 - self.risk_aversion)
        
        if effective_confidence < self.confidence_threshold:
            return {
                "action": "hold",
                "reason": f"low_confidence_{effective_confidence:.2f}"
            }
        
        # Check if prediction change is significant
        if abs(predicted_change) < self.min_prediction_change:
            return {
                "action": "hold",
                "reason": f"predicted_change_{predicted_change:.2%}_below_threshold"
            }
        
        # Calculate position size based on confidence and predicted change
        if predicted_change > 0:
            # Buy signal
            # Position size increases with confidence and predicted change
            position_pct = min(0.5, effective_confidence * abs(predicted_change) * 2)
            buy_amount_usd = portfolio_cash * position_pct
            amount_btc = buy_amount_usd / current_price if current_price > 0 else 0
            
            if amount_btc > 0.001:
                return {
                    "action": "buy",
                    "amount_btc": amount_btc,
                    "confidence": effective_confidence,
                    "predicted_change": predicted_change,
                    "reason": f"high_confidence_buy_{effective_confidence:.2f}"
                }
        
        elif predicted_change < 0:
            # Sell signal
            position_pct = min(0.5, effective_confidence * abs(predicted_change) * 2)
            amount_btc = portfolio_btc * position_pct
            
            if amount_btc > 0.001:
                return {
                    "action": "sell",
                    "amount_btc": amount_btc,
                    "confidence": effective_confidence,
                    "predicted_change": predicted_change,
                    "reason": f"high_confidence_sell_{effective_confidence:.2f}"
                }
        
        return {
            "action": "hold",
            "reason": "no_clear_signal"
        }


class UserDefinedStrategy:
    """User-defined trading strategy with custom rules."""
    
    def __init__(self, rules: Dict[str, any]):
        """
        Initialize user-defined strategy.
        
        Args:
            rules: Dictionary containing custom trading rules
                Example: {
                    "buy_condition": "predicted_price > current_price * 1.05",
                    "sell_condition": "predicted_price < current_price * 0.95",
                    "buy_amount_pct": 0.2,
                    "sell_amount_pct": 0.2
                }
        """
        self.rules = rules
    
    def decide(
        self,
        current_price: float,
        predicted_price: float,
        portfolio_cash: float,
        portfolio_btc: float,
        **kwargs
    ) -> Dict[str, any]:
        """
        Make trading decision based on user-defined rules.
        
        Args:
            current_price: Current BTC price
            predicted_price: Model's predicted price
            portfolio_cash: Available cash
            portfolio_btc: Current BTC holdings
            **kwargs: Additional context for rule evaluation
            
        Returns:
            Dictionary with 'action' and optional 'amount'
        """
        # Evaluate buy condition
        buy_condition = self.rules.get("buy_condition", "")
        if buy_condition:
            try:
                # Simple evaluation (in production, use safer evaluation)
                buy_condition_eval = buy_condition.replace(
                    "predicted_price", str(predicted_price)
                ).replace(
                    "current_price", str(current_price)
                )
                
                if eval(buy_condition_eval):
                    buy_pct = float(self.rules.get("buy_amount_pct", 0.2))
                    buy_amount_usd = portfolio_cash * buy_pct
                    amount_btc = buy_amount_usd / current_price if current_price > 0 else 0
                    
                    if amount_btc > 0.001:
                        return {
                            "action": "buy",
                            "amount_btc": amount_btc,
                            "reason": "user_rule_buy"
                        }
            except Exception:
                pass
        
        # Evaluate sell condition
        sell_condition = self.rules.get("sell_condition", "")
        if sell_condition:
            try:
                sell_condition_eval = sell_condition.replace(
                    "predicted_price", str(predicted_price)
                ).replace(
                    "current_price", str(current_price)
                )
                
                if eval(sell_condition_eval):
                    sell_pct = float(self.rules.get("sell_amount_pct", 0.2))
                    amount_btc = portfolio_btc * sell_pct
                    
                    if amount_btc > 0.001:
                        return {
                            "action": "sell",
                            "amount_btc": amount_btc,
                            "reason": "user_rule_sell"
                        }
            except Exception:
                pass
        
        return {
            "action": "hold",
            "reason": "user_rules_no_match"
        }




