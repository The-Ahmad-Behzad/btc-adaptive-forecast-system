import React, { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { getHistoricalData, getEvaluationHistory, getForecast } from "../services/api";

export default function MonitoringCandlestickChart({ selectedModelType, daysBack }) {
  const [historicalData, setHistoricalData] = useState([]);
  const [evaluationData, setEvaluationData] = useState([]);
  const [forecastData, setForecastData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [debugInfo, setDebugInfo] = useState(null);

  useEffect(() => {
    loadChartData();
  }, [selectedModelType, daysBack]);

  const loadChartData = async (isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    try {
      // Fetch historical data
      const histData = await getHistoricalData(daysBack || 60);
      // Handle different response formats
      let histArray = [];
      if (Array.isArray(histData)) {
        histArray = histData;
      } else if (histData && histData.data) {
        histArray = Array.isArray(histData.data) ? histData.data : [];
      } else if (histData && Array.isArray(histData.historical)) {
        histArray = histData.historical;
      }
      console.log("Historical data loaded:", histArray.length, "points");
      setHistoricalData(histArray);

      // Fetch forecast data as fallback (predictions exist in forecast tab)
      try {
        const forecast = await getForecast(24);
        if (forecast && forecast.predictions) {
          setForecastData(forecast.predictions);
          console.log("Forecast data loaded:", Object.keys(forecast.predictions));
        }
      } catch (err) {
        console.warn("Failed to fetch forecast data:", err);
      }

      // Fetch evaluation history
      let evalData;
      try {
        evalData = await getEvaluationHistory(selectedModelType, 200);
      } catch (err) {
        console.error("Failed to fetch evaluation history:", err);
        // Continue with empty evaluations if API fails
        evalData = { evaluations: [] };
      }
      const evaluations = evalData.evaluations || [];
      console.log("Raw evaluations received:", evaluations.length);
      
      // Filter and process evaluations that have both true_values and predicted_values
      const validEvaluations = evaluations.filter(evaluation => {
        const hasTrueValues = evaluation.true_values && Array.isArray(evaluation.true_values) && evaluation.true_values.length > 0;
        const hasPredValues = evaluation.predicted_values && Array.isArray(evaluation.predicted_values) && evaluation.predicted_values.length > 0;
        const hasDates = evaluation.evaluation_dates && Array.isArray(evaluation.evaluation_dates) && evaluation.evaluation_dates.length > 0;
        
        // Also check for prediction_date (single date) if evaluation_dates is missing
        const hasPredictionDate = evaluation.prediction_date;
        
        return (hasTrueValues && hasPredValues && (hasDates || hasPredictionDate));
      });
      
      console.log("Valid evaluations after filtering:", validEvaluations.length);
      
      // Process evaluations to ensure dates are properly formatted
      const processedEvaluations = validEvaluations.map(evaluation => {
        // If evaluation_dates is missing but we have prediction_date, create evaluation_dates array
        if (!evaluation.evaluation_dates && evaluation.prediction_date) {
          evaluation.evaluation_dates = [evaluation.prediction_date];
        }
        
        // Ensure evaluation_dates, true_values, and predicted_values are arrays
        if (!Array.isArray(evaluation.evaluation_dates)) {
          evaluation.evaluation_dates = evaluation.evaluation_dates ? [evaluation.evaluation_dates] : [];
        }
        if (!Array.isArray(evaluation.true_values)) {
          evaluation.true_values = evaluation.true_values ? [evaluation.true_values] : [];
        }
        if (!Array.isArray(evaluation.predicted_values)) {
          evaluation.predicted_values = evaluation.predicted_values ? [evaluation.predicted_values] : [];
        }
        
        return evaluation;
      });
      
      console.log("Processed evaluations:", processedEvaluations.length);
      setEvaluationData(processedEvaluations);
      
      // Store debug info
      setDebugInfo({
        totalEvaluations: evaluations.length,
        validEvaluations: processedEvaluations.length,
        historicalPoints: histArray.length,
        sampleEvaluation: processedEvaluations[0] || null
      });
    } catch (err) {
      console.error("Error loading chart data:", err);
      setDebugInfo({ error: err.message });
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleRefresh = () => {
    loadChartData(true);
  };

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8 text-center">
        <div className="animate-spin text-4xl mb-4">⏳</div>
        <p className="text-gray-600 text-sm">Loading chart data...</p>
      </div>
    );
  }

  if (!historicalData || historicalData.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8 text-center">
        <p className="text-gray-600 text-sm">No historical data available.</p>
      </div>
    );
  }

  // Prepare historical candlestick trace
  const traceHist = {
    x: historicalData.map((d) => new Date(d.Date || d.date)),
    open: historicalData.map((d) => d.Open || d.open),
    high: historicalData.map((d) => d.High || d.high),
    low: historicalData.map((d) => d.Low || d.low),
    close: historicalData.map((d) => d.Close || d.close),
    type: "candlestick",
    name: "BTC-USD (Historical)",
    increasing: { line: { color: "green" } },
    decreasing: { line: { color: "red" } },
  };

  const traces = [traceHist];

  // Add forecast predictions if available (even without evaluations)
  if (forecastData && historicalData.length > 0) {
    try {
      const lastHistPoint = historicalData[historicalData.length - 1];
      const lastDate = new Date(lastHistPoint.Date || lastHistPoint.date);
      
      // Validate last date
      if (isNaN(lastDate.getTime())) {
        console.warn("Invalid last historical date, skipping forecast display");
      } else {
        let forecastDates = [];
        
        // Use forecast dates if available
        if (forecastData.dates && Array.isArray(forecastData.dates) && forecastData.dates.length > 0) {
          forecastDates = forecastData.dates
            .map((d) => {
              const date = new Date(d);
              return isNaN(date.getTime()) ? null : date;
            })
            .filter(d => d !== null);
        } else {
          // Generate dates sequentially after last historical date
          const forecastLength = forecastData.ensemble?.length || forecastData.arima?.length || 0;
          forecastDates = Array.from(
            { length: forecastLength },
            (_, i) => new Date(lastDate.getTime() + (i + 1) * 24 * 3600 * 1000)
          );
        }

        // Add ensemble forecast (primary prediction line)
        if (forecastData.ensemble && Array.isArray(forecastData.ensemble) && forecastData.ensemble.length > 0) {
          // Ensure arrays match in length
          const minLength = Math.min(forecastDates.length, forecastData.ensemble.length);
          if (minLength > 0) {
            traces.push({
              x: forecastDates.slice(0, minLength),
              y: forecastData.ensemble.slice(0, minLength).map(v => typeof v === 'number' ? v : parseFloat(v)).filter(v => !isNaN(v)),
              mode: "lines+markers",
              name: "Ensemble Forecast",
              line: { color: "orange", width: 2, dash: "dash" },
              marker: { size: 6, color: "orange" },
            });
          }
        }

        // Add other model forecasts if available
        if (forecastData.arima && Array.isArray(forecastData.arima) && forecastData.arima.length > 0) {
          const minLength = Math.min(forecastDates.length, forecastData.arima.length);
          if (minLength > 0) {
            traces.push({
              x: forecastDates.slice(0, minLength),
              y: forecastData.arima.slice(0, minLength).map(v => typeof v === 'number' ? v : parseFloat(v)).filter(v => !isNaN(v)),
              mode: "lines",
              name: "ARIMA Forecast",
              line: { color: "blue", width: 1, dash: "dot" },
              showlegend: true,
            });
          }
        }
      }
    } catch (err) {
      console.error("Error adding forecast traces:", err);
    }
  }

  // Process evaluation data to create prediction traces and error bands
  const evaluatedPoints = [];
  
  console.log("Processing evaluation data:", evaluationData.length, "evaluations");
  
  evaluationData.forEach((evaluation, evalIdx) => {
    const evalDates = evaluation.evaluation_dates || [];
    const trueVals = evaluation.true_values || [];
    const predVals = evaluation.predicted_values || [];
    const rmse = evaluation.rmse || 0;
    const mae = evaluation.mae || 0;
    const mape = evaluation.mape || 0;

    console.log(`Evaluation ${evalIdx}:`, {
      datesCount: evalDates.length,
      trueValsCount: trueVals.length,
      predValsCount: predVals.length,
      rmse,
      mae,
      mape
    });

    // Match each evaluation point with historical data
    evalDates.forEach((evalDateStr, idx) => {
      if (idx >= trueVals.length || idx >= predVals.length) {
        console.log(`Skipping index ${idx}: array length mismatch`);
        return;
      }

      // Handle date parsing - support both string and Date objects
      let evalDate;
      if (evalDateStr instanceof Date) {
        evalDate = evalDateStr;
      } else if (typeof evalDateStr === 'string') {
        evalDate = new Date(evalDateStr);
      } else {
        console.log(`Invalid date format at index ${idx}:`, evalDateStr);
        return;
      }

      // Check if date is valid
      if (isNaN(evalDate.getTime())) {
        console.log(`Invalid date at index ${idx}:`, evalDateStr);
        return;
      }

      const trueVal = parseFloat(trueVals[idx]);
      const predVal = parseFloat(predVals[idx]);

      if (isNaN(trueVal) || isNaN(predVal)) {
        console.log(`Invalid values at index ${idx}:`, { trueVal: trueVals[idx], predVal: predVals[idx] });
        return;
      }

      // Find matching historical data point (within 2 days for more flexibility)
      const histMatch = historicalData.find((h) => {
        const histDate = new Date(h.Date || h.date);
        if (isNaN(histDate.getTime())) return false;
        // Use 2 days tolerance for better matching
        return Math.abs(histDate.getTime() - evalDate.getTime()) < 2 * 24 * 60 * 60 * 1000;
      });

      if (histMatch) {
        evaluatedPoints.push({
          date: evalDate,
          trueValue: trueVal,
          predictedValue: predVal,
          rmse: rmse,
          mae: mae,
          mape: mape,
        });
      } else {
        // Even if no historical match, still add the point (it might be a future prediction)
        evaluatedPoints.push({
          date: evalDate,
          trueValue: trueVal,
          predictedValue: predVal,
          rmse: rmse,
          mae: mae,
          mape: mape,
        });
      }
    });
  });
  
  console.log("Total evaluated points:", evaluatedPoints.length);

  // Sort evaluated points by date
  evaluatedPoints.sort((a, b) => a.date - b.date);

  if (evaluatedPoints.length > 0) {
    const predDates = evaluatedPoints.map((p) => p.date);
    const predValues = evaluatedPoints.map((p) => p.predictedValue);
    const trueValues = evaluatedPoints.map((p) => p.trueValue);

    // Add predicted price line
    traces.push({
      x: predDates,
      y: predValues,
      mode: "lines+markers",
      name: "Predicted Price",
      line: { color: "orange", width: 2, dash: "dash" },
      marker: { size: 6, color: "orange" },
    });

    // Add actual price line (for evaluated points)
    traces.push({
      x: predDates,
      y: trueValues,
      mode: "lines+markers",
      name: "Actual Price (Evaluated)",
      line: { color: "blue", width: 2 },
      marker: { size: 6, color: "blue" },
    });

    // Calculate error bands for RMSE
    const rmseUpper = evaluatedPoints.map((p) => p.predictedValue + p.rmse);
    const rmseLower = evaluatedPoints.map((p) => p.predictedValue - p.rmse);

    // Add RMSE error band (upper bound first, then lower with fill to it)
    traces.push({
      x: predDates,
      y: rmseUpper,
      mode: "lines",
      name: "RMSE Upper Bound",
      line: { color: "rgba(255, 0, 0, 0.3)", width: 1 },
      showlegend: false,
      hoverinfo: "skip",
    });

    // Add RMSE error band (lower) with fill to previous trace
    traces.push({
      x: predDates,
      y: rmseLower,
      mode: "lines",
      name: "RMSE Error Band",
      line: { color: "rgba(255, 0, 0, 0.3)", width: 1 },
      fill: "tonexty",
      fillcolor: "rgba(255, 0, 0, 0.1)",
      showlegend: true,
    });

    // Calculate error bands for MAE
    const maeUpper = evaluatedPoints.map((p) => p.predictedValue + p.mae);
    const maeLower = evaluatedPoints.map((p) => p.predictedValue - p.mae);

    // Add MAE error band (upper bound first, then lower with fill to it)
    traces.push({
      x: predDates,
      y: maeUpper,
      mode: "lines",
      name: "MAE Upper Bound",
      line: { color: "rgba(0, 0, 255, 0.3)", width: 1 },
      showlegend: false,
      hoverinfo: "skip",
    });

    // Add MAE error band (lower) with fill to previous trace
    traces.push({
      x: predDates,
      y: maeLower,
      mode: "lines",
      name: "MAE Error Band",
      line: { color: "rgba(0, 0, 255, 0.3)", width: 1 },
      fill: "tonexty",
      fillcolor: "rgba(0, 0, 255, 0.1)",
      showlegend: true,
    });

    // Calculate error bands for MAPE
    const mapeUpper = evaluatedPoints.map((p) => p.predictedValue * (1 + p.mape / 100));
    const mapeLower = evaluatedPoints.map((p) => p.predictedValue * (1 - p.mape / 100));

    // Add MAPE error band (upper bound first, then lower with fill to it)
    traces.push({
      x: predDates,
      y: mapeUpper,
      mode: "lines",
      name: "MAPE Upper Bound",
      line: { color: "rgba(0, 255, 0, 0.3)", width: 1 },
      showlegend: false,
      hoverinfo: "skip",
    });

    // Add MAPE error band (lower) with fill to previous trace
    traces.push({
      x: predDates,
      y: mapeLower,
      mode: "lines",
      name: "MAPE Error Band",
      line: { color: "rgba(0, 255, 0, 0.3)", width: 1 },
      fill: "tonexty",
      fillcolor: "rgba(0, 255, 0, 0.1)",
      showlegend: true,
    });
  }

  const layout = {
    title: {
      text: "Bitcoin Price - Actual vs Predicted with Error Overlays",
      font: { size: 18, color: "#1f2937", family: "Inter, sans-serif" },
      x: 0.5,
      xanchor: "center",
    },
    xaxis: {
      title: { text: "Date", font: { size: 14, color: "#4b5563" } },
      gridcolor: "#e5e7eb",
      showgrid: true,
      type: "date",
    },
    yaxis: {
      title: { text: "Price (USD)", font: { size: 14, color: "#4b5563" } },
      gridcolor: "#e5e7eb",
      showgrid: true,
    },
    autosize: true,
    plot_bgcolor: "#ffffff",
    paper_bgcolor: "#ffffff",
    legend: {
      orientation: "h",
      x: 0.5,
      xanchor: "center",
      y: -0.15,
      font: { size: 12 },
      bgcolor: "rgba(255, 255, 255, 0.8)",
    },
    hovermode: "x unified",
    margin: { l: 60, r: 30, t: 60, b: 80 },
    height: 600,
  };

  return (
    <div className="w-full">
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-600">
          {evaluatedPoints.length > 0 ? (
            <span>Showing {evaluatedPoints.length} evaluated prediction points</span>
          ) : (
            <span className="text-yellow-600">
              No evaluated predictions found. Run retrospective evaluation to generate data.
            </span>
          )}
        </div>
        <button
          onClick={handleRefresh}
          disabled={refreshing || loading}
          className={`px-4 py-2 rounded-lg font-semibold text-sm text-white shadow-sm transition-all ${
            refreshing || loading
              ? "bg-gray-400 cursor-not-allowed"
              : "bg-primary-600 hover:bg-primary-700"
          }`}
        >
          {refreshing ? (
            <span className="flex items-center gap-2">
              <span className="animate-spin">⏳</span> Refreshing...
            </span>
          ) : (
            <span className="flex items-center gap-2">
              🔄 Refresh Chart
            </span>
          )}
        </button>
      </div>
      
      {debugInfo && process.env.NODE_ENV === 'development' && (
        <div className="mb-4 p-2 bg-gray-100 rounded text-xs text-gray-600">
          <strong>Debug:</strong> {debugInfo.totalEvaluations} total, {debugInfo.validEvaluations} valid, {debugInfo.historicalPoints} historical points
        </div>
      )}
      
      <Plot
        data={traces}
        layout={layout}
        style={{ width: "100%", height: "600px" }}
        config={{
          responsive: true,
          displayModeBar: true,
          displaylogo: false,
          modeBarButtonsToRemove: ["pan2d", "lasso2d"],
        }}
      />
    </div>
  );
}

