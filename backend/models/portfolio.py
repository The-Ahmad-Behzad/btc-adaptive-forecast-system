# backend/models/portfolio.py
"""
Portfolio management model for simulated BTC-USD trading.
Tracks cash, holdings, transactions, and performance metrics.
"""
from datetime import datetime
from typing import List, Dict, Optional, Any
import numpy as np
from backend.api.db import get_db


class Portfolio:
    """Represents a simulated trading portfolio."""
    
    def __init__(
        self,
        initial_cash: float = 10000.0,
        portfolio_id: str = "default",
        load_from_db: bool = True
    ):
        """
        Initialize portfolio.
        
        Args:
            initial_cash: Starting cash amount (USD)
            portfolio_id: Unique identifier for this portfolio
            load_from_db: Whether to load existing portfolio from database
        """
        self.portfolio_id = portfolio_id
        self.db = get_db()
        self.portfolios_collection = self.db.get_collection("portfolios")
        
        if load_from_db:
            existing = self._load_from_db()
            if existing:
                self.cash = existing.get("cash", initial_cash)
                self.btc_holdings = existing.get("btc_holdings", 0.0)
                self.transactions = existing.get("transactions", [])
                self.start_date = existing.get("start_date")
                if isinstance(self.start_date, str):
                    self.start_date = datetime.fromisoformat(self.start_date.replace("Z", ""))
                self.created_at = existing.get("created_at")
                if isinstance(self.created_at, str):
                    self.created_at = datetime.fromisoformat(self.created_at.replace("Z", ""))
            else:
                self._initialize_new(initial_cash)
        else:
            self._initialize_new(initial_cash)
    
    def _initialize_new(self, initial_cash: float):
        """Initialize new portfolio."""
        self.cash = initial_cash
        self.btc_holdings = 0.0
        self.transactions = []
        self.start_date = datetime.utcnow()
        self.created_at = datetime.utcnow()
        self._save_to_db()
    
    def _load_from_db(self) -> Optional[Dict]:
        """Load portfolio state from database."""
        return self.portfolios_collection.find_one({"portfolio_id": self.portfolio_id})
    
    def _save_to_db(self) -> bool:
        """
        Save portfolio state to database.
        
        Returns:
            True if save succeeded, False otherwise
        """
        try:
            # Serialize transactions to ensure all datetime objects are converted
            serialized_transactions = []
            for tx in self.transactions:
                serialized_tx = tx.copy()
                timestamp = tx.get("timestamp")
                if isinstance(timestamp, datetime):
                    serialized_tx["timestamp"] = timestamp.isoformat()
                elif hasattr(timestamp, 'isoformat'):
                    serialized_tx["timestamp"] = timestamp.isoformat()
                serialized_transactions.append(serialized_tx)
            
            doc = {
                "portfolio_id": self.portfolio_id,
                "cash": self.cash,
                "btc_holdings": self.btc_holdings,
                "transactions": serialized_transactions,
                "start_date": self.start_date.isoformat() if hasattr(self.start_date, 'isoformat') else str(self.start_date),
                "created_at": self.created_at.isoformat() if isinstance(self.created_at, datetime) else self.created_at,
                "last_updated": datetime.utcnow().isoformat()
            }
            
            self.portfolios_collection.update_one(
                {"portfolio_id": self.portfolio_id},
                {"$set": doc},
                upsert=True
            )
            return True
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"Failed to save portfolio to database: {e}")
            return False
    
    def get_current_btc_price(self) -> float:
        """Get current BTC price from historical data."""
        historical = self.db.get_collection("btc_historical")
        # Use capital letter field name (Date) as stored by ingestion
        latest = historical.find_one({}, sort=[("Date", -1)])
        
        # Support both capital and lowercase for compatibility
        close_price = latest.get("Close") if latest else None
        if not close_price and latest:
            close_price = latest.get("close")
        if close_price:
            return float(close_price)
        
        return 50000.0  # Default fallback price
    
    def get_total_value(self) -> float:
        """
        Calculate total portfolio value (cash + BTC holdings at current price).
        
        Returns:
            Total portfolio value in USD
        """
        current_price = self.get_current_btc_price()
        return self.cash + (self.btc_holdings * current_price)
    
    def buy(self, amount_btc: float, price: Optional[float] = None) -> Dict[str, Any]:
        """
        Execute a buy order.
        
        Args:
            amount_btc: Amount of BTC to buy
            price: Price per BTC (default: current market price)
            
        Returns:
            Transaction result dictionary
        """
        if amount_btc <= 0:
            raise ValueError("Amount must be positive")
        
        if price is None:
            price = self.get_current_btc_price()
        
        total_cost = amount_btc * price
        
        if total_cost > self.cash:
            raise ValueError(f"Insufficient cash: need ${total_cost:.2f}, have ${self.cash:.2f}")
        
        # Execute trade
        self.cash -= total_cost
        self.btc_holdings += amount_btc
        
        # Record transaction
        transaction_timestamp = datetime.utcnow()
        transaction = {
            "timestamp": transaction_timestamp,
            "type": "buy",
            "action": "buy",  # Keep for backward compatibility
            "amount_btc": amount_btc,
            "price": price,
            "total_cost": total_cost,
            "cash_after": self.cash,
            "btc_holdings_after": self.btc_holdings
        }
        
        self.transactions.append(transaction)
        save_success = self._save_to_db()
        
        # Serialize transaction for response (convert datetime to ISO string)
        serialized_transaction = transaction.copy()
        serialized_transaction["timestamp"] = transaction_timestamp.isoformat()
        
        return {
            "status": "success",
            "transaction": serialized_transaction,
            "portfolio_value": self.get_total_value(),
            "save_success": save_success
        }
    
    def sell(self, amount_btc: float, price: Optional[float] = None) -> Dict[str, Any]:
        """
        Execute a sell order.
        
        Args:
            amount_btc: Amount of BTC to sell
            price: Price per BTC (default: current market price)
            
        Returns:
            Transaction result dictionary
        """
        if amount_btc <= 0:
            raise ValueError("Amount must be positive")
        
        if amount_btc > self.btc_holdings:
            raise ValueError(f"Insufficient BTC holdings: need {amount_btc}, have {self.btc_holdings}")
        
        if price is None:
            price = self.get_current_btc_price()
        
        total_revenue = amount_btc * price
        
        # Execute trade
        self.cash += total_revenue
        self.btc_holdings -= amount_btc
        
        # Record transaction
        transaction_timestamp = datetime.utcnow()
        transaction = {
            "timestamp": transaction_timestamp,
            "type": "sell",
            "action": "sell",  # Keep for backward compatibility
            "amount_btc": amount_btc,
            "price": price,
            "total_revenue": total_revenue,
            "cash_after": self.cash,
            "btc_holdings_after": self.btc_holdings
        }
        
        self.transactions.append(transaction)
        save_success = self._save_to_db()
        
        # Serialize transaction for response (convert datetime to ISO string)
        serialized_transaction = transaction.copy()
        serialized_transaction["timestamp"] = transaction_timestamp.isoformat()
        
        return {
            "status": "success",
            "transaction": serialized_transaction,
            "portfolio_value": self.get_total_value(),
            "save_success": save_success
        }
    
    def hold(self) -> Dict[str, Any]:
        """
        Hold position (no action).
        
        Returns:
            Current portfolio status
        """
        return {
            "status": "hold",
            "cash": self.cash,
            "btc_holdings": self.btc_holdings,
            "portfolio_value": self.get_total_value(),
            "current_btc_price": self.get_current_btc_price()
        }
    
    def get_returns(self) -> Dict[str, float]:
        """
        Calculate portfolio returns.
        
        Returns:
            Dictionary with total_return, daily_return, cumulative_return
        """
        initial_value = self.cash + (self.btc_holdings * self.get_current_btc_price())
        # For simplicity, we'll use initial cash as baseline
        initial_cash_value = self.cash + self.btc_holdings * self.get_current_btc_price()
        
        # Get historical portfolio values if available
        portfolio_history = self._get_portfolio_history()
        
        if len(portfolio_history) < 2:
            return {
                "total_return": 0.0,
                "daily_return": 0.0,
                "cumulative_return": 0.0
            }
        
        # Calculate returns
        initial_val = portfolio_history[0]["value"]
        current_val = self.get_total_value()
        
        total_return = ((current_val - initial_val) / initial_val) * 100 if initial_val > 0 else 0.0
        
        # Calculate daily returns
        daily_returns = []
        for i in range(1, len(portfolio_history)):
            prev_val = portfolio_history[i-1]["value"]
            curr_val = portfolio_history[i]["value"]
            if prev_val > 0:
                daily_return = ((curr_val - prev_val) / prev_val) * 100
                daily_returns.append(daily_return)
        
        avg_daily_return = np.mean(daily_returns) if daily_returns else 0.0
        cumulative_return = total_return
        
        return {
            "total_return": float(total_return),
            "daily_return": float(avg_daily_return),
            "cumulative_return": float(cumulative_return)
        }
    
    def get_volatility(self, days: int = 30) -> float:
        """
        Calculate portfolio volatility (rolling standard deviation of returns).
        
        Args:
            days: Number of days to consider
            
        Returns:
            Volatility percentage
        """
        portfolio_history = self._get_portfolio_history(days=days)
        
        if len(portfolio_history) < 2:
            return 0.0
        
        # Calculate daily returns
        returns = []
        for i in range(1, len(portfolio_history)):
            prev_val = portfolio_history[i-1]["value"]
            curr_val = portfolio_history[i]["value"]
            if prev_val > 0:
                daily_return = ((curr_val - prev_val) / prev_val) * 100
                returns.append(daily_return)
        
        if len(returns) == 0:
            return 0.0
        
        volatility = float(np.std(returns))
        return volatility
    
    def get_sharpe_ratio(self, risk_free_rate: float = 0.02, days: int = 30) -> float:
        """
        Calculate Sharpe ratio.
        
        Args:
            risk_free_rate: Annual risk-free rate (default: 0.02 = 2%)
            days: Number of days to consider
            
        Returns:
            Sharpe ratio
        """
        returns = self.get_returns()
        daily_return_pct = returns.get("daily_return", 0.0)  # Already in percentage
        volatility_pct = self.get_volatility(days=days)  # Already in percentage
        
        # Handle edge cases
        if volatility_pct == 0 or np.isnan(volatility_pct) or np.isinf(volatility_pct):
            return 0.0
        
        # Convert percentage to decimal for calculations
        daily_return_decimal = daily_return_pct / 100.0
        volatility_decimal = volatility_pct / 100.0
        
        # Annualize: daily return * 365, volatility * sqrt(365)
        annualized_return = daily_return_decimal * 365
        annualized_volatility = volatility_decimal * np.sqrt(365)
        
        # Risk-free rate is already annual (0.02 = 2% annual)
        excess_return = annualized_return - risk_free_rate
        
        # Calculate Sharpe ratio
        if annualized_volatility == 0:
            return 0.0
        
        sharpe = excess_return / annualized_volatility
        
        # Handle invalid results
        if np.isnan(sharpe) or np.isinf(sharpe):
            return 0.0
        
        return float(sharpe)
    
    def _get_portfolio_history(self, days: int = 90) -> List[Dict]:
        """
        Get historical portfolio values.
        
        Args:
            days: Number of days to retrieve
            
        Returns:
            List of portfolio value snapshots
        """
        # Get transaction history and reconstruct portfolio values
        history = []
        
        # If no transactions, just return current state
        if len(self.transactions) == 0:
            history.append({
                "date": self.start_date if hasattr(self, 'start_date') else datetime.utcnow(),
                "value": self.get_total_value(),
                "cash": self.cash,
                "btc_holdings": self.btc_holdings
            })
            history.append({
                "date": datetime.utcnow(),
                "value": self.get_total_value(),
                "cash": self.cash,
                "btc_holdings": self.btc_holdings
            })
            return history
        
        # Start with initial state (before first transaction)
        # Get initial cash from start_date or first transaction
        initial_cash = self.cash
        initial_btc = self.btc_holdings
        
        # Work backwards from transactions to find initial state
        for transaction in reversed(self.transactions):
            if transaction.get("action") == "buy" or transaction.get("type") == "buy":
                initial_cash += transaction.get("total_cost", 0)
                initial_btc -= transaction.get("amount_btc", 0)
            elif transaction.get("action") == "sell" or transaction.get("type") == "sell":
                initial_cash -= transaction.get("total_revenue", 0)
                initial_btc += transaction.get("amount_btc", 0)
        
        # Add initial state
        start_timestamp = self.start_date if hasattr(self, 'start_date') and self.start_date else datetime.utcnow()
        if isinstance(start_timestamp, str):
            start_timestamp = datetime.fromisoformat(start_timestamp.replace("Z", ""))
        
        initial_price = self.get_current_btc_price()
        initial_value = initial_cash + (initial_btc * initial_price)
        
        history.append({
            "date": start_timestamp,
            "value": float(initial_value),
            "cash": float(initial_cash),
            "btc_holdings": float(initial_btc)
        })
        
        # Add transaction points
        current_cash = initial_cash
        current_btc = initial_btc
        
        for transaction in self.transactions:
            if transaction.get("action") == "buy" or transaction.get("type") == "buy":
                current_cash -= transaction.get("total_cost", 0)
                current_btc += transaction.get("amount_btc", 0)
            elif transaction.get("action") == "sell" or transaction.get("type") == "sell":
                current_cash += transaction.get("total_revenue", 0)
                current_btc -= transaction.get("amount_btc", 0)
            
            timestamp = transaction.get("timestamp")
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp.replace("Z", ""))
            
            # Get price at that time
            price = transaction.get("price", self.get_current_btc_price())
            value = current_cash + (current_btc * price)
            
            history.append({
                "date": timestamp,
                "value": float(value),
                "cash": float(current_cash),
                "btc_holdings": float(current_btc)
            })
        
        # Add current state
        history.append({
            "date": datetime.utcnow(),
            "value": float(self.get_total_value()),
            "cash": float(self.cash),
            "btc_holdings": float(self.btc_holdings)
        })
        
        return history
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """
        Get comprehensive performance metrics.
        
        Returns:
            Dictionary with returns, volatility, Sharpe ratio, and portfolio value history
        """
        returns = self.get_returns()
        volatility = self.get_volatility()
        sharpe = self.get_sharpe_ratio()
        history = self._get_portfolio_history()
        
        # Format value_history with proper date serialization and validation
        formatted_history = []
        for h in history:
            date_val = h.get("date")
            if isinstance(date_val, datetime):
                date_str = date_val.isoformat()
            elif isinstance(date_val, str):
                date_str = date_val
            else:
                date_str = str(date_val) if date_val else datetime.utcnow().isoformat()
            
            value_val = h.get("value")
            # Ensure value is a valid float
            try:
                value_float = float(value_val)
                if np.isnan(value_float) or np.isinf(value_float):
                    continue  # Skip invalid values
            except (ValueError, TypeError):
                continue  # Skip invalid values
            
            formatted_history.append({
                "date": date_str,
                "value": value_float
            })
        
        return {
            "returns": returns,
            "volatility": volatility,
            "sharpe_ratio": sharpe,
            "current_value": self.get_total_value(),
            "cash": self.cash,
            "btc_holdings": self.btc_holdings,
            "current_btc_price": self.get_current_btc_price(),
            "value_history": formatted_history,
            "transaction_count": len(self.transactions)
        }

