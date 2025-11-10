import React, { useEffect, useState } from "react";
import Plot from "react-plotly.js";
import { getEvaluationHistory } from "../services/api";

export default function CandlestickChart({ data, forecast }) {
  const [evaluationData, setEvaluationData] = useState(null);
  const [loadingEval, setLoadingEval] = useState(false);

  // Fetch evaluation data for error overlays
  useEffect(() => {
    if (forecast && forecast.dates) {
      setLoadingEval(true);
      getEvaluationHistory(null, 100)
        .then((result) => {
          if (result.evaluations && result.evaluations.length > 0) {
            setEvaluationData(result.evaluations);
          }
        })
        .catch((err) => {
          console.warn("Could not fetch evaluation data:", err);
        })
        .finally(() => {
          setLoadingEval(false);
        });
    }
  }, [forecast]);

  if (!data || data.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-8 text-center">
        <p className="text-gray-600 text-sm">No data available.</p>
        <p className="text-xs text-gray-500 mt-1">Please refresh data to view the chart.</p>
      </div>
    );
  }

  // --- Historical candlestick trace ---
  // Backend returns Date, Open, High, Low, Close (capital letters)
  const traceHist = {
    x: data.map((d) => new Date(d.Date || d.date)),
    open: data.map((d) => d.Open || d.open),
    high: data.map((d) => d.High || d.high),
    low: data.map((d) => d.Low || d.low),
    close: data.map((d) => d.Close || d.close),
    type: "candlestick",
    name: "BTC-USD (Historical)",
    increasing: { line: { color: "green" } },
    decreasing: { line: { color: "red" } },
  };

  const traces = [traceHist];

  // --- Forecast overlays ---
  if (forecast && (forecast.ensemble || forecast.arima || forecast.moving_average)) {
    // ✅ If backend provided exact forecast dates, use them
    let forecastDates = [];
    if (forecast.dates && forecast.dates.length > 0) {
      forecastDates = forecast.dates.map((d) => new Date(d));
    } else {
      // 🧭 Otherwise, generate dates sequentially after last observed date
      const lastDate = new Date(data[data.length - 1].Date || data[data.length - 1].date);
      forecastDates = Array.from(
        { length: forecast.ensemble?.length || 0 },
        (_, i) => new Date(lastDate.getTime() + (i + 1) * 24 * 3600 * 1000) // 24h per step
      );
    }

    // --- Add model forecast traces ---
    if (forecast.moving_average) {
      traces.push({
        x: forecastDates,
        y: forecast.moving_average,
        mode: "lines",
        name: "Moving Average Forecast",
        line: { color: "gray", dash: "dot", width: 2 },
      });
    }

    if (forecast.arima) {
      traces.push({
        x: forecastDates,
        y: forecast.arima,
        mode: "lines",
        name: "ARIMA Forecast",
        line: { color: "blue", width: 2 },
      });
    }

    if (forecast.gru) {
      traces.push({
        x: forecastDates,
        y: forecast.gru,
        mode: "lines",
        name: "GRU Forecast",
        line: { color: "pink", dash:"dashdot", width: 2 },
      });
    }

    if (forecast.ensemble) {
      traces.push({
        x: forecastDates,
        y: forecast.ensemble,
        mode: "lines",
        name: "Ensemble Forecast",
        line: { color: "orange", dash: "dashdot", width: 3 },
      });
    }

    // --- Error overlays: Show deviation between predicted and actual ---
    if (evaluationData && evaluationData.length > 0) {
      // Match evaluation dates with forecast dates
      const errorBars = [];
      const errorPercentages = [];
      const errorDates = [];

      evaluationData.forEach((evaluation) => {
        if (evaluation.evaluation_dates && evaluation.true_values && evaluation.predicted_values) {
          evaluation.evaluation_dates.forEach((evalDate, idx) => {
            const dateObj = new Date(evalDate);
            // Find matching forecast date
            const forecastIdx = forecastDates.findIndex(
              (fd) => Math.abs(fd - dateObj) < 24 * 60 * 60 * 1000 // Within 1 day
            );

            if (forecastIdx >= 0 && idx < evaluation.true_values.length && idx < evaluation.predicted_values.length) {
              const trueVal = evaluation.true_values[idx];
              const predVal = evaluation.predicted_values[idx];
              const error = Math.abs(trueVal - predVal);
              const errorPct = ((error / trueVal) * 100);

              errorBars.push(error);
              errorPercentages.push(errorPct);
              errorDates.push(dateObj);
            }
          });
        }
      });

      if (errorBars.length > 0) {
        // Add error bars trace
        traces.push({
          x: errorDates,
          y: errorBars,
          type: "scatter",
          mode: "markers",
          name: "Prediction Error (Abs)",
          marker: {
            color: errorPercentages.map((pct) => pct > 5 ? "red" : pct > 2 ? "orange" : "green"),
            size: 8,
            symbol: "circle",
            opacity: 0.7,
          },
          yaxis: "y2",
          showlegend: true,
        });

        // Add percentage error trace
        traces.push({
          x: errorDates,
          y: errorPercentages,
          type: "scatter",
          mode: "lines+markers",
          name: "Error Percentage",
          line: { color: "purple", dash: "dot", width: 2 },
          marker: { size: 4 },
          yaxis: "y3",
        });
      }
    }
  }

  const layout = {
    title: {
      text: "Bitcoin (BTC-USD) — Historical + Forecast with Error Overlays",
      font: { size: 18, color: "#1f2937", family: "Inter, sans-serif" },
      x: 0.5,
      xanchor: "center",
    },
    xaxis: { 
      title: { text: "Date", font: { size: 14, color: "#4b5563" } },
      gridcolor: "#e5e7eb",
      showgrid: true,
    },
    yaxis: { 
      title: { text: "Price (USD)", font: { size: 14, color: "#4b5563" } },
      domain: [0.35, 1.0],
      gridcolor: "#e5e7eb",
      showgrid: true,
    },
    yaxis2: {
      title: { text: "Absolute Error (USD)", font: { size: 12, color: "#6b7280" } },
      overlaying: "y",
      side: "right",
      domain: [0, 0.32],
      gridcolor: "#f3f4f6",
    },
    yaxis3: {
      title: { text: "Error %", font: { size: 12, color: "#6b7280" } },
      overlaying: "y",
      side: "right",
      domain: [0, 0.32],
      showgrid: false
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
    margin: { l: 60, r: 50, t: 60, b: 80 },
  };

  return (
    <div className="w-full">
    <Plot
      data={traces}
      layout={layout}
      style={{ width: "100%", height: "600px" }}
        config={{ 
          responsive: true,
          displayModeBar: true,
          displaylogo: false,
          modeBarButtonsToRemove: ['pan2d', 'lasso2d'],
        }}
    />
    </div>
  );
}

