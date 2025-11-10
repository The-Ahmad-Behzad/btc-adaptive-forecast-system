// frontend/src/services/api.js

import axios from "axios";

// Use proxy in dev, or direct URL in production
const API_BASE = import.meta.env.DEV ? "/api" : "http://localhost:5000/api";

export const pingServer = async () => {
  const res = await axios.get(`${API_BASE}/ping`);
  return res.data;
};

export const getHistoricalData = async (days = null, limit = null) => {
  // Prefer days parameter for date-based filtering, fallback to limit
  const params = new URLSearchParams();
  if (days !== null) {
    params.append("days", days);
  } else if (limit !== null) {
    params.append("limit", limit);
  } else {
    // Default to 60 days if neither specified
    params.append("days", 60);
  }
  const res = await axios.get(`${API_BASE}/historical?${params}`);
  return res.data;
};

export const triggerIngestion = async (start, end) => {
  const res = await axios.post(`${API_BASE}/ingest`, { start, end });
  return res.data;
};

export const getForecast = async (horizon = 24) => {
  const res = await axios.post(`${API_BASE}/forecast`, { horizon });
  return res.data;
};

export const getEvaluationHistory = async (modelType = null, limit = 50) => {
  const params = new URLSearchParams();
  if (modelType) params.append("model_type", modelType);
  params.append("limit", limit);
  const res = await axios.get(`${API_BASE}/evaluation/history?${params}`);
  return res.data;
};

export const triggerEvaluation = async (daysBack = 7) => {
  const res = await axios.post(`${API_BASE}/evaluation/evaluate`, { days_back: daysBack });
  return res.data;
};

export const triggerRetrospectiveEvaluation = async (days = 10, useGru = false) => {
  const res = await axios.post(`${API_BASE}/evaluation/retrospective`, { days, use_gru: useGru });
  return res.data;
};

export const getMonitoringMetrics = async (daysBack = 30, modelType = null) => {
  const params = new URLSearchParams();
  params.append("days_back", daysBack);
  if (modelType) params.append("model_type", modelType);
  const res = await axios.get(`${API_BASE}/monitoring/metrics?${params}`);
  return res.data;
};

export const getRecentErrors = async (limit = 20, modelType = null) => {
  const params = new URLSearchParams();
  params.append("limit", limit);
  if (modelType) params.append("model_type", modelType);
  const res = await axios.get(`${API_BASE}/monitoring/recent-errors?${params}`);
  return res.data;
};

export const getPortfolioStatus = async (portfolioId = "default") => {
  const res = await axios.get(`${API_BASE}/portfolio/status?portfolio_id=${portfolioId}`);
  return res.data;
};

export const getPortfolioPerformance = async (portfolioId = "default") => {
  const res = await axios.get(`${API_BASE}/portfolio/performance?portfolio_id=${portfolioId}`);
  return res.data;
};

export const getPortfolioHistory = async (portfolioId = "default", limit = 50) => {
  const res = await axios.get(`${API_BASE}/portfolio/history?portfolio_id=${portfolioId}&limit=${limit}`);
  return res.data;
};

export const initializePortfolio = async (initialCash = 10000, portfolioId = "default") => {
  const res = await axios.post(`${API_BASE}/portfolio/initialize?portfolio_id=${portfolioId}`, {
    initial_cash: initialCash
  });
  return res.data;
};

export const buyBTC = async (amountBtc, price = null, portfolioId = "default") => {
  const res = await axios.post(`${API_BASE}/portfolio/buy?portfolio_id=${portfolioId}`, {
    amount_btc: amountBtc,
    price: price
  });
  return res.data;
};

export const sellBTC = async (amountBtc, price = null, portfolioId = "default") => {
  const res = await axios.post(`${API_BASE}/portfolio/sell?portfolio_id=${portfolioId}`, {
    amount_btc: amountBtc,
    price: price
  });
  return res.data;
};

export const executeStrategy = async (strategyType, strategyParams = {}, execute = false, portfolioId = "default") => {
  const res = await axios.post(`${API_BASE}/portfolio/strategy?portfolio_id=${portfolioId}`, {
    strategy_type: strategyType,
    strategy_params: strategyParams,
    execute: execute
  });
  return res.data;
};

