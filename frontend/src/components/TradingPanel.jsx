// frontend/src/components/TradingPanel.jsx
import React, { useState, useEffect } from "react";
import {
  getPortfolioStatus,
  buyBTC,
  sellBTC,
  executeStrategy,
} from "../services/api";

export default function TradingPanel({ onTradeComplete }) {
  const [portfolio, setPortfolio] = useState(null);
  const [buyAmount, setBuyAmount] = useState("");
  const [sellAmount, setSellAmount] = useState("");
  const [strategyType, setStrategyType] = useState("baseline");
  const [strategyParams, setStrategyParams] = useState({});
  const [executing, setExecuting] = useState(false);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    loadPortfolio();
    const interval = setInterval(loadPortfolio, 5000); // Refresh every 5s
    return () => clearInterval(interval);
  }, []);

  const loadPortfolio = async () => {
    try {
      const status = await getPortfolioStatus();
      setPortfolio(status);
    } catch (err) {
      console.error("Error loading portfolio:", err);
    }
  };

  const handleBuy = async () => {
    const amount = parseFloat(buyAmount);
    if (!amount || amount <= 0) {
      setMessage({ type: "error", text: "Invalid amount" });
      return;
    }

    setExecuting(true);
    try {
      const result = await buyBTC(amount);
      setMessage({ type: "success", text: `Bought ${amount} BTC successfully` });
      setBuyAmount("");
      loadPortfolio();
      if (onTradeComplete) onTradeComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.error || "Buy failed" });
    } finally {
      setExecuting(false);
    }
  };

  const handleSell = async () => {
    const amount = parseFloat(sellAmount);
    if (!amount || amount <= 0) {
      setMessage({ type: "error", text: "Invalid amount" });
      return;
    }

    setExecuting(true);
    try {
      const result = await sellBTC(amount);
      setMessage({ type: "success", text: `Sold ${amount} BTC successfully` });
      setSellAmount("");
      loadPortfolio();
      if (onTradeComplete) onTradeComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.error || "Sell failed" });
    } finally {
      setExecuting(false);
    }
  };

  const handleStrategy = async () => {
    setExecuting(true);
    try {
      const result = await executeStrategy(strategyType, strategyParams, true);
      setMessage({
        type: result.decision?.action === "hold" ? "info" : "success",
        text: `Strategy decision: ${result.decision?.action} - ${result.decision?.reason}`,
      });
      loadPortfolio();
      if (onTradeComplete) onTradeComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.response?.data?.error || "Strategy execution failed" });
    } finally {
      setExecuting(false);
    }
  };

  if (!portfolio) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="text-center">
          <div className="animate-spin text-4xl mb-4">⏳</div>
          <p className="text-gray-600 font-medium">Loading portfolio...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200 space-y-6">
      <h3 className="text-lg font-bold text-gray-800">Trading Panel</h3>

      {/* Current Portfolio Info */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 bg-gray-50 rounded-lg border border-gray-200">
        <div className="text-center md:text-left">
          <p className="text-sm text-gray-600 mb-1">Cash</p>
          <p className="text-xl font-bold text-gray-800">${portfolio.cash?.toFixed(2)}</p>
        </div>
        <div className="text-center md:text-left">
          <p className="text-sm text-gray-600 mb-1">BTC Holdings</p>
          <p className="text-xl font-bold text-gray-800">{portfolio.btc_holdings?.toFixed(6)}</p>
        </div>
        <div className="text-center md:text-left">
          <p className="text-sm text-gray-600 mb-1">Total Value</p>
          <p className="text-xl font-bold text-gray-800">${portfolio.total_value?.toFixed(2)}</p>
        </div>
      </div>

      {/* Buy/Sell Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-green-50 p-4 rounded-lg border border-green-200">
          <h4 className="font-semibold text-gray-800 mb-3">Buy BTC</h4>
          <div className="flex gap-2">
            <input
              type="number"
              value={buyAmount}
              onChange={(e) => setBuyAmount(e.target.value)}
              placeholder="Amount (BTC)"
              className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-transparent text-sm"
              step="0.001"
              min="0"
            />
            <button
              onClick={handleBuy}
              disabled={executing || !buyAmount}
              className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
                executing || !buyAmount
                  ? "bg-gray-400 cursor-not-allowed"
                  : "bg-green-600 hover:bg-green-700"
              }`}
            >
              {executing ? <span className="animate-spin">⏳</span> : "Buy"}
            </button>
          </div>
        </div>

        <div className="bg-red-50 p-4 rounded-lg border border-red-200">
          <h4 className="font-semibold text-gray-800 mb-3">Sell BTC</h4>
          <div className="flex gap-2">
            <input
              type="number"
              value={sellAmount}
              onChange={(e) => setSellAmount(e.target.value)}
              placeholder="Amount (BTC)"
              className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent text-sm"
              step="0.001"
              min="0"
            />
            <button
              onClick={handleSell}
              disabled={executing || !sellAmount}
              className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
                executing || !sellAmount
                  ? "bg-gray-400 cursor-not-allowed"
                  : "bg-red-600 hover:bg-red-700"
              }`}
            >
              {executing ? <span className="animate-spin">⏳</span> : "Sell"}
            </button>
          </div>
        </div>
      </div>

      {/* Strategy Execution */}
      <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
        <h4 className="font-semibold text-gray-800 mb-3">Trading Strategy</h4>
        <div className="space-y-3">
          <select
            value={strategyType}
            onChange={(e) => setStrategyType(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-sm bg-white"
          >
            <option value="baseline">Baseline Strategy</option>
            <option value="momentum">Momentum Strategy</option>
            <option value="model">Model-Based Strategy</option>
          </select>
          <button
            onClick={handleStrategy}
            disabled={executing}
            className={`w-full px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
              executing
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-primary-600 hover:bg-primary-700"
            }`}
          >
            {executing ? (
              <span className="flex items-center justify-center gap-2">
                <span className="animate-spin">⏳</span> Executing...
              </span>
            ) : (
              "Execute Strategy"
            )}
          </button>
        </div>
      </div>

      {/* Message Display */}
      {message && (
        <div
          className={`p-3 rounded-lg border ${
            message.type === "success"
              ? "bg-green-50 border-green-200 text-green-800"
              : message.type === "error"
              ? "bg-red-50 border-red-200 text-red-800"
              : "bg-blue-50 border-blue-200 text-blue-800"
          }`}
        >
          <div className="flex items-center gap-2">
            <span>
              {message.type === "success" ? "✅" : message.type === "error" ? "❌" : "ℹ️"}
            </span>
            <p className="text-sm font-medium">{message.text}</p>
          </div>
        </div>
      )}
    </div>
  );
}




