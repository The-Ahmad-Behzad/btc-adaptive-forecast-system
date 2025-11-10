// frontend/src/components/MonitoringDashboard.jsx
import React, { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import {
  getMonitoringMetrics,
  getRecentErrors,
  getEvaluationHistory,
  triggerEvaluation,
  triggerRetrospectiveEvaluation,
} from "../services/api";
import MonitoringCandlestickChart from "./MonitoringCandlestickChart";

export default function MonitoringDashboard() {
  const [metrics, setMetrics] = useState(null);
  const [errors, setErrors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedModelType, setSelectedModelType] = useState(null);
  const [daysBack, setDaysBack] = useState(30);
  const [evaluating, setEvaluating] = useState(false);
  const [evaluationResult, setEvaluationResult] = useState(null);
  const [runningRetrospective, setRunningRetrospective] = useState(false);
  const [retrospectiveResult, setRetrospectiveResult] = useState(null);

  useEffect(() => {
    loadMonitoringData();
    const interval = setInterval(loadMonitoringData, 60000); // Refresh every minute
    return () => clearInterval(interval);
  }, [selectedModelType, daysBack]);

  const loadMonitoringData = async () => {
    setLoading(true);
    try {
      // Load metrics
      const metricsData = await getMonitoringMetrics(daysBack, selectedModelType);
      setMetrics(metricsData);

      // Load recent errors
      const errorsData = await getRecentErrors(20, selectedModelType);
      setErrors(errorsData.errors || []);
    } catch (err) {
      console.error("Error loading monitoring data:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleTriggerEvaluation = async () => {
    setEvaluating(true);
    setEvaluationResult(null);
    try {
      const result = await triggerEvaluation(7);
      setEvaluationResult(result);
      // Reload monitoring data after evaluation
      await loadMonitoringData();
    } catch (err) {
      console.error("Error triggering evaluation:", err);
      setEvaluationResult({ error: err.message || "Failed to trigger evaluation" });
    } finally {
      setEvaluating(false);
    }
  };

  const handleRetrospectiveEvaluation = async () => {
    setRunningRetrospective(true);
    setRetrospectiveResult(null);
    try {
      const result = await triggerRetrospectiveEvaluation(10, false);
      setRetrospectiveResult(result);
      // Wait a bit then reload monitoring data
      setTimeout(() => {
        loadMonitoringData();
      }, 2000);
    } catch (err) {
      console.error("Error triggering retrospective evaluation:", err);
      setRetrospectiveResult({ error: err.message || "Failed to trigger retrospective evaluation" });
    } finally {
      setRunningRetrospective(false);
    }
  };

  if (loading && !metrics) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="text-center">
          <div className="animate-spin text-4xl mb-4">⏳</div>
          <p className="text-gray-600 font-medium">Loading monitoring data...</p>
        </div>
      </div>
    );
  }

  // Prepare metrics charts data
  const metricsChartData = metrics?.metrics || [];
  
  // Convert date strings to Date objects for proper Plotly handling
  const processedData = metricsChartData.map((m) => {
    // Parse date string (format: YYYY-MM-DD)
    const dateStr = m.date;
    const dateObj = new Date(dateStr + "T12:00:00"); // Add noon time to ensure proper date parsing
    return {
      date: dateObj,
      rmse: m.rmse || 0,
      mae: m.mae || 0,
      mape: m.mape || 0,
    };
  });

  // Individual traces for each metric
  const rmseTrace = {
    x: processedData.map((d) => d.date),
    y: processedData.map((d) => d.rmse),
    type: "scatter",
    mode: "lines+markers",
    name: "RMSE",
    line: { color: "red", width: 2 },
    marker: { size: 8 },
  };

  const maeTrace = {
    x: processedData.map((d) => d.date),
    y: processedData.map((d) => d.mae),
    type: "scatter",
    mode: "lines+markers",
    name: "MAE",
    line: { color: "blue", width: 2 },
    marker: { size: 8 },
  };

  const mapeTrace = {
    x: processedData.map((d) => d.date),
    y: processedData.map((d) => d.mape),
    type: "scatter",
    mode: "lines+markers",
    name: "MAPE (%)",
    line: { color: "green", width: 2 },
    marker: { size: 8 },
  };

  // Common layout configuration
  const commonLayout = {
    xaxis: { 
      title: "Date",
      type: "date",
      tickformat: "%Y-%m-%d",
      showgrid: true,
      gridcolor: "#e5e7eb",
      range: processedData.length > 0 ? [
        new Date(processedData[0].date.getTime() - 86400000), // 1 day before
        new Date(processedData[processedData.length - 1].date.getTime() + 86400000) // 1 day after
      ] : undefined,
    },
    yaxis: { 
      showgrid: true,
      gridcolor: "#e5e7eb",
      rangemode: "tozero",
    },
    autosize: true,
    height: 350,
    hovermode: "x unified",
    showlegend: false,
    margin: { l: 60, r: 30, t: 20, b: 60 },
    plot_bgcolor: "#fafafa",
    paper_bgcolor: "white",
  };

  return (
    <div className="w-full space-y-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-800 mb-1">Model Performance Monitoring</h2>
        <p className="text-sm text-gray-600">Track and analyze model performance metrics</p>
      </div>

      {/* Filters and Actions */}
      <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200">
        <div className="flex flex-wrap gap-3 items-center">
          <select
            value={selectedModelType || ""}
            onChange={(e) => setSelectedModelType(e.target.value || null)}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-sm bg-white"
          >
            <option value="">All Models</option>
            <option value="moving_average">Moving Average</option>
            <option value="arima">ARIMA</option>
            <option value="gru">GRU</option>
            <option value="ensemble">Ensemble</option>
          </select>

          <select
            value={daysBack}
            onChange={(e) => setDaysBack(parseInt(e.target.value))}
            className="px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent text-sm bg-white"
          >
            <option value={7}>Last 7 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last 90 Days</option>
          </select>

          <button
            onClick={handleTriggerEvaluation}
            disabled={evaluating}
            className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
              evaluating
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-primary-600 hover:bg-primary-700"
            }`}
          >
            {evaluating ? (
              <span className="flex items-center gap-2">
                <span className="animate-spin">⏳</span> Evaluating...
              </span>
            ) : (
              "Trigger Evaluation"
            )}
          </button>

          <button
            onClick={handleRetrospectiveEvaluation}
            disabled={runningRetrospective}
            className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
              runningRetrospective
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-green-600 hover:bg-green-700"
            }`}
            title="Generate predictions for last 10 days and evaluate them (populates monitoring dashboard)"
          >
            {runningRetrospective ? (
              <span className="flex items-center gap-2">
                <span className="animate-spin">⏳</span> Running...
              </span>
            ) : (
              "Generate Retrospective Data"
            )}
          </button>
        </div>
      </div>

      {/* Evaluation Result */}
      {evaluationResult && (
        <div className={`p-3 rounded-lg border ${
          evaluationResult.error 
            ? "bg-red-50 border-red-200" 
            : "bg-green-50 border-green-200"
        }`}>
          {evaluationResult.error ? (
            <div className="flex items-center gap-2">
              <span className="text-red-600">❌</span>
              <p className="text-red-700 text-sm font-medium">{evaluationResult.error}</p>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <span className="text-green-600">✅</span>
              <p className="text-green-700 text-sm font-medium">
                Evaluation complete: {evaluationResult.evaluated || 0} predictions evaluated, {evaluationResult.pending || 0} still pending
              </p>
            </div>
          )}
        </div>
      )}

      {/* Retrospective Evaluation Result */}
      {retrospectiveResult && (
        <div className={`p-3 rounded-lg border ${
          retrospectiveResult.error 
            ? "bg-red-50 border-red-200" 
            : "bg-blue-50 border-blue-200"
        }`}>
          {retrospectiveResult.error ? (
            <div className="flex items-center gap-2">
              <span className="text-red-600">❌</span>
              <p className="text-red-700 text-sm font-medium">{retrospectiveResult.error}</p>
            </div>
          ) : (
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-blue-600">ℹ️</span>
                <p className="text-blue-700 text-sm font-semibold">{retrospectiveResult.message || "Retrospective evaluation started"}</p>
              </div>
              <p className="text-xs text-blue-600 ml-5">
                Generating predictions for last {retrospectiveResult.days || 10} days. This may take a few minutes. 
                The monitoring dashboard will update automatically when complete.
              </p>
            </div>
          )}
        </div>
      )}

      {/* Metrics Over Time Charts - 3 Separate Charts */}
      {metricsChartData.length > 0 ? (
        <div className="grid grid-cols-1 gap-6">
          {/* RMSE Chart */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h3 className="text-lg font-bold text-gray-800 mb-4">RMSE ({selectedModelType || "All Models"})</h3>
            <Plot
              data={[rmseTrace]}
              layout={{
                ...commonLayout,
                yaxis: { 
                  ...commonLayout.yaxis,
                  title: "RMSE",
                },
              }}
              style={{ width: "100%", height: "350px" }}
              config={{ responsive: true, displayModeBar: true }}
            />
          </div>

          {/* MAE Chart */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h3 className="text-lg font-bold text-gray-800 mb-4">MAE ({selectedModelType || "All Models"})</h3>
            <Plot
              data={[maeTrace]}
              layout={{
                ...commonLayout,
                yaxis: { 
                  ...commonLayout.yaxis,
                  title: "MAE",
                },
              }}
              style={{ width: "100%", height: "350px" }}
              config={{ responsive: true, displayModeBar: true }}
            />
          </div>

          {/* MAPE Chart */}
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
            <h3 className="text-lg font-bold text-gray-800 mb-4">MAPE (%) ({selectedModelType || "All Models"})</h3>
            <Plot
              data={[mapeTrace]}
              layout={{
                ...commonLayout,
                yaxis: { 
                  ...commonLayout.yaxis,
                  title: "MAPE (%)",
                },
              }}
              style={{ width: "100%", height: "350px" }}
              config={{ responsive: true, displayModeBar: true }}
            />
          </div>
        </div>
      ) : (
        <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
          <div className="text-center py-8">
            <p className="text-gray-700 font-semibold mb-2">
              No evaluation metrics available yet.
            </p>
            <p className="text-sm text-gray-600 mb-4">
              Evaluation metrics will appear here once forecasts are generated and evaluated.
            </p>
          </div>
        </div>
      )}

      {/* Candlestick Chart with Error Overlays */}
      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h3 className="text-lg font-bold text-gray-800 mb-4">
          Bitcoin Price - Actual vs Predicted with Error Overlays ({selectedModelType || "All Models"})
        </h3>
        <MonitoringCandlestickChart 
          selectedModelType={selectedModelType} 
          daysBack={daysBack} 
        />
      </div>

      {/* Recent Errors Table */}
      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200">
        <h3 className="text-lg font-bold text-gray-800 mb-4">Recent Prediction Errors</h3>
        {errors.length > 0 ? (
          <div className="overflow-x-auto rounded-lg border border-gray-200">
            <table className="min-w-full table-auto">
              <thead>
                <tr className="bg-gray-50">
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Timestamp</th>
                  <th className="px-4 py-3 text-left text-xs font-semibold text-gray-700 uppercase">Model</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">RMSE</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">MAE</th>
                  <th className="px-4 py-3 text-right text-xs font-semibold text-gray-700 uppercase">MAPE (%)</th>
                </tr>
              </thead>
              <tbody>
                {errors.map((error, idx) => (
                  <tr key={idx} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-3 text-sm text-gray-700">
                      {new Date(error.timestamp).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-1 rounded text-xs font-semibold bg-primary-100 text-primary-800">
                        {error.model_type}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right text-sm text-gray-700">
                      {error.rmse?.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right text-sm text-gray-700">
                      {error.mae?.toFixed(2)}
                    </td>
                    <td className="px-4 py-3 text-right text-sm font-semibold text-gray-900">
                      {error.mape?.toFixed(2)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-8">
            <p className="text-gray-500 text-sm">No recent errors to display</p>
          </div>
        )}
      </div>
    </div>
  );
}




