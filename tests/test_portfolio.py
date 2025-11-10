# tests/test_portfolio.py
"""
Tests for portfolio management.
"""
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.models.portfolio import Portfolio
from backend.api.db import get_db


def test_portfolio_initialization():
    """Test portfolio initialization."""
    portfolio = Portfolio(portfolio_id="test_portfolio", load_from_db=False)
    
    assert portfolio.cash > 0
    assert portfolio.btc_holdings == 0
    assert len(portfolio.transactions) == 0
    
    print("✅ test_portfolio_initialization passed")


def test_portfolio_buy():
    """Test buy operation."""
    portfolio = Portfolio(portfolio_id="test_buy", load_from_db=False, initial_cash=10000)
    
    initial_cash = portfolio.cash
    result = portfolio.buy(0.1, price=50000)
    
    assert result["status"] == "success"
    assert portfolio.cash < initial_cash
    assert portfolio.btc_holdings > 0
    assert portfolio.btc_holdings == 0.1
    
    print("✅ test_portfolio_buy passed")


def test_portfolio_sell():
    """Test sell operation."""
    portfolio = Portfolio(portfolio_id="test_sell", load_from_db=False, initial_cash=10000)
    
    # First buy
    portfolio.buy(0.1, price=50000)
    initial_btc = portfolio.btc_holdings
    
    # Then sell
    result = portfolio.sell(0.05, price=51000)
    
    assert result["status"] == "success"
    assert portfolio.btc_holdings < initial_btc
    assert portfolio.btc_holdings == 0.05
    
    print("✅ test_portfolio_sell passed")


def test_portfolio_metrics():
    """Test performance metrics calculation."""
    portfolio = Portfolio(portfolio_id="test_metrics", load_from_db=False, initial_cash=10000)
    
    # Execute some trades
    portfolio.buy(0.1, price=50000)
    
    metrics = portfolio.get_performance_metrics()
    
    assert "returns" in metrics
    assert "volatility" in metrics
    assert "sharpe_ratio" in metrics
    assert "current_value" in metrics
    
    print("✅ test_portfolio_metrics passed")


def cleanup_test_portfolios():
    """Clean up test portfolios."""
    db = get_db()
    portfolios_collection = db.get_collection("portfolios")
    portfolios_collection.delete_many({"portfolio_id": {"$regex": "^test_"}})
    print("🧹 Cleaned up test portfolios")


if __name__ == "__main__":
    try:
        test_portfolio_initialization()
        test_portfolio_buy()
        test_portfolio_sell()
        test_portfolio_metrics()
        print("\n✅ All portfolio tests passed!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cleanup_test_portfolios()




