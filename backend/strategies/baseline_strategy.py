# backend/strategies/baseline_strategy.py
"""
Baseline trading strategies using simple rule-based logic.
"""
from typing import Dict, Optional
import numpy as np


class BaselineStrategy:
    """Simple rule-based trading strategy."""
    
    def __init__(self, buy_threshold: float = 0.02, sell_threshold: float = -0.02):
        """
        Initialize baseline strategy.
        
        Args:
            buy_threshold: Buy when prediction exceeds current price by this percentage
            sell_threshold: Sell when prediction is below current price by this percentage
        """
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
    
    def decide(
        self,
        current_price: float,
        predicted_price: float,
        portfolio_cash: float,
        portfolio_btc: float
    ) -> Dict[str, any]:
        """
        Make trading decision based on prediction vs current price.
        
        Args:
            current_price: Current BTC price
            predicted_price: Model's predicted price
            portfolio_cash: Available cash
            portfolio_btc: Current BTC holdings
            
        Returns:
            Dictionary with 'action' ('buy', 'sell', 'hold') and optional 'amount'
        """
        if predicted_price is None or current_price is None:
            return {"action": "hold", "reason": "missing_price_data"}
        
        price_change_pct = (predicted_price - current_price) / current_price
        
        if price_change_pct > self.buy_threshold:
            # Predicted price increase - consider buying
            # Buy with 20% of available cash
            buy_amount_usd = portfolio_cash * 0.2
            amount_btc = buy_amount_usd / current_price if current_price > 0 else 0
            
            if amount_btc > 0.001:  # Minimum trade size
                return {
                    "action": "buy",
                    "amount_btc": amount_btc,
                    "reason": f"predicted_increase_{price_change_pct:.2%}"
                }
        
        elif price_change_pct < self.sell_threshold:
            # Predicted price decrease - consider selling
            # Sell 20% of holdings
            amount_btc = portfolio_btc * 0.2
            
            if amount_btc > 0.001:  # Minimum trade size
                return {
                    "action": "sell",
                    "amount_btc": amount_btc,
                    "reason": f"predicted_decrease_{price_change_pct:.2%}"
                }
        
        return {
            "action": "hold",
            "reason": f"predicted_change_{price_change_pct:.2%}_within_thresholds"
        }


class MomentumStrategy:
    """Momentum-based trading strategy."""
    
    def __init__(self, lookback_periods: int = 5):
        """
        Initialize momentum strategy.
        
        Args:
            lookback_periods: Number of periods to look back for momentum calculation
        """
        self.lookback_periods = lookback_periods
    
    def decide(
        self,
        price_history: np.ndarray,
        predicted_price: float,
        portfolio_cash: float,
        portfolio_btc: float
    ) -> Dict[str, any]:
        """
        Make trading decision based on price momentum.
        
        Args:
            price_history: Recent price history (most recent last)
            predicted_price: Model's predicted price
            portfolio_cash: Available cash
            portfolio_btc: Current BTC holdings
            
        Returns:
            Dictionary with 'action' and optional 'amount'
        """
        if len(price_history) < self.lookback_periods:
            return {"action": "hold", "reason": "insufficient_history"}
        
        # Calculate momentum (rate of change)
        recent_prices = price_history[-self.lookback_periods:]
        momentum = (recent_prices[-1] - recent_prices[0]) / recent_prices[0]
        
        current_price = price_history[-1]
        predicted_change = (predicted_price - current_price) / current_price
        
        # Buy if both momentum and prediction are positive
        if momentum > 0.01 and predicted_change > 0.01:
            buy_amount_usd = portfolio_cash * 0.25
            amount_btc = buy_amount_usd / current_price if current_price > 0 else 0
            
            if amount_btc > 0.001:
                return {
                    "action": "buy",
                    "amount_btc": amount_btc,
                    "reason": f"positive_momentum_{momentum:.2%}_and_prediction"
                }
        
        # Sell if both momentum and prediction are negative
        elif momentum < -0.01 and predicted_change < -0.01:
            amount_btc = portfolio_btc * 0.25
            
            if amount_btc > 0.001:
                return {
                    "action": "sell",
                    "amount_btc": amount_btc,
                    "reason": f"negative_momentum_{momentum:.2%}_and_prediction"
                }
        
        return {
            "action": "hold",
            "reason": f"mixed_signals_momentum_{momentum:.2%}_prediction_{predicted_change:.2%}"
        }




