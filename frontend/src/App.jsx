// src/App.jsx
import React, { useEffect, useState } from "react";
import { getHistoricalData, triggerIngestion, pingServer, getForecast } from "./services/api";
import CandlestickChart from "./components/CandlestickChart";
import HorizonSelector from "./components/HorizonSelector";
import MonitoringDashboard from "./components/MonitoringDashboard";
import PortfolioDashboard from "./components/PortfolioDashboard";
import TradingPanel from "./components/TradingPanel";
import Sidebar from "./components/Sidebar";
import { useDataMode } from "./contexts/DataModeContext";

export default function App() {
  const { dataMode, isPreloadedMode, toggleDataMode } = useDataMode();
  const [data, setData] = useState([]);
  const [horizon, setHorizon] = useState(24);
  const [status, setStatus] = useState("Checking backend...");
  const [statusColor, setStatusColor] = useState("text-gray-500");
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState("forecast"); // 'forecast', 'monitoring', 'portfolio'

  const [forecast, setForecast] = useState(null);     // 🆕 Holds forecast results
  const [forecasting, setForecasting] = useState(false);  // 🆕 Forecast loading flag

  // 🔁 Check backend health periodically
  useEffect(() => {
    const checkBackend = async () => {
      try {
        const ping = await pingServer();
        if (ping && ping.status === "ok") {
          setStatus("🟢 Backend Connected");
          setStatusColor("text-green-600");
        } else {
          setStatus("🔴 Backend not reachable");
          setStatusColor("text-red-600");
        }
      } catch (err) {
        setStatus("🔴 Backend not reachable");
        setStatusColor("text-red-600");
      }
    };

    checkBackend();
    const interval = setInterval(checkBackend, 10000); // recheck every 10s
    return () => clearInterval(interval);
  }, []);

  // 🔽 Fetch initial data when backend is available
  useEffect(() => {
    async function init() {
      try {
        const ping = await pingServer();
        if (ping.status === "ok") {
          // Fetch last 60 days of data for better chart visibility
          const res = await getHistoricalData(60);
          setData(res.data || res);
          setStatus("🟢 Backend Connected");
          setStatusColor("text-green-600");
        } else {
          setStatus("🔴 Backend not reachable");
          setStatusColor("text-red-600");
        }
      } catch (err) {
        setStatus("🔴 Backend not reachable");
        setStatusColor("text-red-600");
      }
    }
    init();
  }, []);

  const handleRefresh = async () => {
    setLoading(true);
    try {
      const today = new Date().toISOString().split("T")[0];
      // Use a reasonable start date (1 year ago from today)
      const startDate = new Date();
      startDate.setFullYear(startDate.getFullYear() - 1);
      const startDateStr = startDate.toISOString().split("T")[0];
      
      const res = await triggerIngestion(startDateStr, today);
      console.log("Ingestion triggered:", res);
      // Fetch last 60 days of data for better chart visibility
      const newData = await getHistoricalData(60);
      setData(newData.data || newData);
    } catch (err) {
      console.error("Ingestion error:", err);
      alert(`Error triggering ingestion: ${err.message || err}`);
    } finally {
      setLoading(false);
    }
  };

  // 🧠 Forecast trigger
  const handleForecast = async () => {
    setForecasting(true);
    try {
      const res = await getForecast(horizon);
      setForecast(res.predictions);
    } catch {
      alert("Error fetching forecast");
    } finally {
      setForecasting(false);
    }
  };


  return (
    <div className="min-h-screen bg-gray-50 flex">
      {/* Sidebar */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Content Area */}
      <div className="flex-1 ml-64">
        {/* Header Bar */}
        <div className="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-10">
          <div className="px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <h1 className="text-2xl font-bold text-gray-800">Bitcoin Forecast & Portfolio System</h1>
            </div>
            <div className="flex items-center gap-4">
              <div className="relative">
                <input
                  type="text"
                  placeholder="Search..."
                  className="px-4 py-2 pl-10 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
                <span className="absolute left-3 top-2.5 text-gray-400">🔍</span>
              </div>
              {/* Data Mode Toggle Button */}
              <button
                onClick={toggleDataMode}
                className={`px-4 py-2 rounded-lg text-xs font-semibold flex items-center gap-2 transition-all duration-200 ${
                  isPreloadedMode
                    ? "bg-purple-100 text-purple-700 hover:bg-purple-200 border border-purple-300"
                    : "bg-blue-100 text-blue-700 hover:bg-blue-200 border border-blue-300"
                }`}
                title={`Currently using ${isPreloadedMode ? 'preloaded' : 'live'} data. Click to switch.`}
              >
                <span className="text-sm">
                  {isPreloadedMode ? "💾" : "🔄"}
                </span>
                <span>{isPreloadedMode ? "Preloaded Data" : "Live Data"}</span>
              </button>
              <div className={`px-3 py-1.5 rounded-full text-xs font-semibold flex items-center gap-2 ${
                statusColor === "text-green-600" 
                  ? "bg-green-100 text-green-700" 
                  : "bg-red-100 text-red-700"
              }`}>
                <span className={`w-2 h-2 rounded-full ${
                  statusColor === "text-green-600" ? "bg-green-500 animate-pulse" : "bg-red-500"
                }`}></span>
                {status.replace("🟢 ", "").replace("🔴 ", "")}
              </div>
            </div>
          </div>
        </div>

        {/* Main Content Container */}
        <div className="p-6">

          {/* Forecast Tab */}
          {activeTab === "forecast" && (
            <div className="space-y-6">
              {/* Action Buttons */}
              <div className="flex flex-wrap gap-4 mb-6">
                <button
                  onClick={handleRefresh}
                  disabled={loading}
                  className={`px-6 py-2.5 rounded-lg font-semibold text-sm text-white shadow-sm transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed ${
                    loading 
                      ? "bg-gray-400" 
                      : "bg-primary-600 hover:bg-primary-700"
                  }`}
                >
                  {loading ? (
                    <span className="flex items-center gap-2">
                      <span className="animate-spin">⏳</span> Updating...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      🔄 Refresh Data
                    </span>
                  )}
                </button>
                <button
                  onClick={handleForecast}
                  disabled={forecasting}
                  className={`px-6 py-2.5 rounded-lg font-semibold text-sm text-white shadow-sm transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed ${
                    forecasting 
                      ? "bg-gray-400" 
                      : "bg-green-600 hover:bg-green-700"
                  }`}
                >
                  {forecasting ? (
                    <span className="flex items-center gap-2">
                      <span className="animate-spin">⏳</span> Forecasting...
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      🔮 Forecast ({horizon}h)
                    </span>
                  )}
                </button>
              </div>

              <HorizonSelector selected={horizon} onChange={setHorizon} />
              
              {/* Chart Card */}
              <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
                <CandlestickChart data={data} forecast={forecast} />
              </div>
              
              {forecast && forecast.metrics && (
                <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
                  <p className="text-gray-700 font-semibold text-center">
                    <span className="text-primary-600">RMSE (Ensemble):</span>{" "}
                    <span className="text-green-600">{forecast.metrics.ensemble?.rmse?.toFixed(2)}</span>
                  </p>
                </div>
              )}
            </div>
          )}

          {/* Monitoring Tab */}
          {activeTab === "monitoring" && (
            <div>
              <MonitoringDashboard />
            </div>
          )}

          {/* Portfolio Tab */}
          {activeTab === "portfolio" && (
            <div className="space-y-6">
              <PortfolioDashboard />
              <TradingPanel onTradeComplete={() => console.log("Trade completed")} />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

