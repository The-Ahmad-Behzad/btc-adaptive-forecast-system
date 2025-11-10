// frontend/src/components/PortfolioDashboard.jsx
import React, { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import {
  getPortfolioStatus,
  getPortfolioPerformance,
  getPortfolioHistory,
  buyBTC,
  sellBTC,
  initializePortfolio,
} from "../services/api";

export default function PortfolioDashboard() {
  const [status, setStatus] = useState(null);
  const [performance, setPerformance] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [initializing, setInitializing] = useState(false);
  const [trading, setTrading] = useState({ type: null, amount: "", loading: false });
  const [initAmount, setInitAmount] = useState("10000");

  useEffect(() => {
    loadPortfolioData();
    const interval = setInterval(loadPortfolioData, 10000); // Refresh every 10s
    return () => clearInterval(interval);
  }, []);

  const loadPortfolioData = async () => {
    try {
      setError(null);
      const [statusData, perfData, historyData] = await Promise.all([
        getPortfolioStatus().catch(err => {
          console.error("Error loading portfolio status:", err);
          return null;
        }),
        getPortfolioPerformance().catch(err => {
          console.error("Error loading portfolio performance:", err);
          return null;
        }),
        getPortfolioHistory().catch(err => {
          console.error("Error loading portfolio history:", err);
          return { transactions: [] };
        }),
      ]);
      setStatus(statusData);
      setPerformance(perfData);
      setTransactions(historyData?.transactions || []);
    } catch (err) {
      console.error("Error loading portfolio data:", err);
      setError(err.message || "Failed to load portfolio data");
    } finally {
      setLoading(false);
    }
  };

  const handleInitialize = async () => {
    const amount = parseFloat(initAmount);
    if (isNaN(amount) || amount <= 0) {
      setError("Please enter a valid initial amount (greater than 0)");
      return;
    }
    
    setInitializing(true);
    setError(null);
    try {
      await initializePortfolio(amount);
      await loadPortfolioData();
    } catch (err) {
      setError(err.response?.data?.error || err.message || "Failed to initialize portfolio");
    } finally {
      setInitializing(false);
    }
  };

  const handleTrade = async (type) => {
    const amount = parseFloat(trading.amount);
    if (isNaN(amount) || amount <= 0) {
      setError(`Please enter a valid ${type === "buy" ? "BTC" : "BTC"} amount (greater than 0)`);
      return;
    }

    setTrading({ ...trading, loading: true });
    setError(null);
    try {
      if (type === "buy") {
        await buyBTC(amount);
      } else {
        await sellBTC(amount);
      }
      setTrading({ type: null, amount: "", loading: false });
      await loadPortfolioData();
    } catch (err) {
      setError(err.response?.data?.error || err.message || `Failed to ${type} BTC`);
      setTrading({ ...trading, loading: false });
    }
  };

  if (loading) {
    return (
      <div className="w-full p-6">
        <div className="flex items-center justify-center py-12">
          <div className="text-center">
            <div className="animate-spin text-4xl mb-4">⏳</div>
            <p className="text-gray-600 font-medium">Loading portfolio...</p>
          </div>
        </div>
      </div>
    );
  }

  if (!status) {
    return (
      <div className="w-full space-y-6 animate-fade-in">
        <h2 className="text-3xl font-bold text-center mb-2 bg-gradient-to-r from-primary-600 to-bitcoin-500 bg-clip-text text-transparent">
          Portfolio Dashboard
        </h2>
        <p className="text-center text-gray-600 mb-8">Get started by initializing your portfolio</p>
        
        {error && (
          <div className="bg-danger-50 border-2 border-danger-200 rounded-xl p-4 shadow-soft animate-slide-up">
            <div className="flex items-center gap-2">
              <span className="text-danger-600 text-xl">⚠️</span>
              <p className="text-danger-700 font-medium">{error}</p>
            </div>
          </div>
        )}

        <div className="bg-white p-8 rounded-2xl shadow-large max-w-md mx-auto border border-gray-100">
          <div className="text-center mb-6">
            <div className="text-5xl mb-4">💼</div>
            <h3 className="text-2xl font-bold text-gray-800 mb-2">Initialize Portfolio</h3>
            <p className="text-sm text-gray-600">
              Start with an initial capital amount to begin trading Bitcoin.
            </p>
          </div>
          <div className="space-y-5">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-2">
                Initial Capital (USD)
              </label>
              <input
                type="number"
                value={initAmount}
                onChange={(e) => setInitAmount(e.target.value)}
                className="w-full px-4 py-3 border-2 border-gray-200 rounded-xl focus:border-primary-500 focus:ring-2 focus:ring-primary-200 transition-all"
                placeholder="10000"
                min="1"
                step="0.01"
              />
            </div>
            <button
              onClick={handleInitialize}
              disabled={initializing}
              className={`w-full px-6 py-3 rounded-xl font-semibold text-white shadow-medium transition-all duration-200 transform ${
                initializing
                  ? "bg-gray-400 cursor-not-allowed"
                  : "bg-gradient-blue hover:shadow-large hover:scale-105"
              }`}
            >
              {initializing ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="animate-spin">⏳</span> Initializing...
                </span>
              ) : (
                "🚀 Initialize Portfolio"
              )}
            </button>
          </div>
        </div>
      </div>
    );
  }

  const valueHistory = performance?.value_history || [];
  const valueChartData = {
    x: valueHistory.map((h) => new Date(h.date)),
    y: valueHistory.map((h) => h.value),
    type: "scatter",
    mode: "lines+markers",
    name: "Portfolio Value",
    line: { color: "blue", width: 3 },
  };

  return (
      <div className="w-full space-y-6">
        <div className="mb-6">
          <h2 className="text-2xl font-bold text-gray-800 mb-1">Portfolio Dashboard</h2>
          <p className="text-sm text-gray-600">Manage your Bitcoin portfolio and trading activities</p>
        </div>

      {/* Error Display */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
            <div className="flex items-center gap-2">
              <span className="text-red-600">⚠️</span>
              <p className="text-red-700 font-medium text-sm">{error}</p>
            </div>
          </div>
        )}

        {/* Trading Panel */}
        <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center gap-2">
          <span>💱</span> Trading
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-green-50 p-4 rounded-lg border border-green-200">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Buy BTC Amount
            </label>
            <div className="flex gap-2">
              <input
                type="number"
                value={trading.type === "buy" ? trading.amount : ""}
                onChange={(e) => setTrading({ ...trading, type: "buy", amount: e.target.value })}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent text-sm"
                placeholder="0.001"
                min="0.00000001"
                step="0.00000001"
              />
              <button
                onClick={() => handleTrade("buy")}
                disabled={trading.loading || !trading.amount || trading.type !== "buy"}
                className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
                  trading.loading || !trading.amount || trading.type !== "buy"
                    ? "bg-gray-400 cursor-not-allowed"
                    : "bg-green-600 hover:bg-green-700"
                }`}
              >
                {trading.loading && trading.type === "buy" ? (
                  <span className="animate-spin">⏳</span>
                ) : (
                  "Buy"
                )}
              </button>
            </div>
            {status && (
              <p className="text-xs text-gray-600 mt-2">
                Max: <span className="text-green-700 font-medium">{((status.cash / status.current_btc_price) || 0).toFixed(8)}</span> BTC
              </p>
            )}
          </div>
          <div className="bg-red-50 p-4 rounded-lg border border-red-200">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Sell BTC Amount
            </label>
            <div className="flex gap-2">
              <input
                type="number"
                value={trading.type === "sell" ? trading.amount : ""}
                onChange={(e) => setTrading({ ...trading, type: "sell", amount: e.target.value })}
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent text-sm"
                placeholder="0.001"
                min="0.00000001"
                step="0.00000001"
              />
              <button
                onClick={() => handleTrade("sell")}
                disabled={trading.loading || !trading.amount || trading.type !== "sell"}
                className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
                  trading.loading || !trading.amount || trading.type !== "sell"
                    ? "bg-gray-400 cursor-not-allowed"
                    : "bg-red-600 hover:bg-red-700"
                }`}
              >
                {trading.loading && trading.type === "sell" ? (
                  <span className="animate-spin">⏳</span>
                ) : (
                  "Sell"
                )}
              </button>
            </div>
            {status && (
              <p className="text-xs text-gray-600 mt-2">
                Available: <span className="text-red-700 font-medium">{status.btc_holdings?.toFixed(8) || 0}</span> BTC
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Current Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
          <p className="text-sm text-gray-600 mb-1">Cash (USD)</p>
          <p className="text-2xl font-bold text-gray-800">${status.cash?.toFixed(2)}</p>
        </div>
        <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
          <p className="text-sm text-gray-600 mb-1">BTC Holdings</p>
          <p className="text-2xl font-bold text-gray-800">{status.btc_holdings?.toFixed(6)}</p>
        </div>
        <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
          <p className="text-sm text-gray-600 mb-1">Portfolio Value</p>
          <p className="text-2xl font-bold text-gray-800">${status.total_value?.toFixed(2)}</p>
        </div>
        <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
          <p className="text-sm text-gray-600 mb-1">BTC Price</p>
          <p className="text-2xl font-bold text-gray-800">${status.current_btc_price?.toFixed(2)}</p>
        </div>
      </div>

      {/* Performance Metrics */}
      {performance && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
            <p className="text-sm text-gray-600 mb-1">Total Return</p>
            <p className={`text-2xl font-bold ${performance.returns?.total_return >= 0 ? 'text-green-600' : 'text-red-600'}`}>
              {performance.returns?.total_return >= 0 ? '↑' : '↓'} {performance.returns?.total_return?.toFixed(2)}%
            </p>
          </div>
          <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
            <p className="text-sm text-gray-600 mb-1">Volatility</p>
            <p className="text-2xl font-bold text-gray-800">{performance.volatility?.toFixed(2)}%</p>
          </div>
          <div className="bg-white p-5 rounded-lg shadow-sm border border-gray-200">
            <p className="text-sm text-gray-600 mb-1">Sharpe Ratio</p>
            <p className="text-2xl font-bold text-primary-600">{performance.sharpe_ratio?.toFixed(3)}</p>
          </div>
        </div>
      )}

      {/* Portfolio Value Chart */}
      {valueHistory.length > 0 && (
        <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <h3 className="text-lg font-bold text-gray-800 mb-4">Portfolio Value Over Time</h3>
          <Plot
            data={[valueChartData]}
            layout={{
              title: "",
              xaxis: { 
                title: "Date",
                type: "date",
                tickformat: "%Y-%m-%d %H:%M",
                showgrid: true,
                gridcolor: "#e5e7eb",
              },
              yaxis: { 
                title: "Value (USD)",
                tickformat: "$,.2f",
                showgrid: true,
                gridcolor: "#e5e7eb",
              },
              autosize: true,
              height: 400,
              hovermode: "x unified",
              plot_bgcolor: "#fafafa",
              paper_bgcolor: "white",
            }}
            style={{ width: "100%", height: "400px" }}
            config={{ responsive: true, displayModeBar: true }}
          />
        </div>
      )}

      {/* Transaction History */}
      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h3 className="text-lg font-bold text-gray-800 mb-4">Transaction History</h3>
        {transactions.length > 0 ? (
          <div className="overflow-x-auto rounded-lg border border-gray-200">
            <table className="min-w-full table-auto">
              <thead>
                <tr className="bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Timestamp</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Type</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">BTC Amount</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">Price (USD)</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">Total (USD)</th>
                </tr>
              </thead>
              <tbody>
                {transactions.slice().reverse().map((tx, idx) => {
                  // Support both "type" and "action" fields for backward compatibility
                  const txType = tx.type || tx.action || "N/A";
                  return (
                  <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm text-gray-700">
                      {new Date(tx.timestamp).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <span className={`px-2 py-1 rounded text-xs font-semibold ${
                        txType === "buy" 
                          ? "bg-green-100 text-green-800" 
                          : txType === "sell"
                          ? "bg-red-100 text-red-800"
                          : "bg-gray-100 text-gray-800"
                      }`}>
                        {txType.toUpperCase()}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right text-sm text-gray-700">
                      {tx.amount_btc?.toFixed(8) || "N/A"}
                    </td>
                    <td className="px-4 py-3 text-right text-sm text-gray-700">
                      ${tx.price?.toFixed(2) || "N/A"}
                    </td>
                    <td className="px-4 py-3 text-right text-sm font-semibold text-gray-900">
                      ${((tx.amount_btc || 0) * (tx.price || 0)).toFixed(2)}
                    </td>
                  </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-500 text-sm">No transactions yet</p>
          </div>
        )}
      </div>
    </div>
  );
}




