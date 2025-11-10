// frontend/src/services/dataService.js
// Service to manage preloaded data and provide unified API interface
import axios from "axios";

// Use proxy in dev, or direct URL in production
const API_BASE = import.meta.env.DEV ? "/api" : "http://localhost:5000/api";

// Cache for preloaded data
let preloadedDataCache = null;
let preloadedDataLoading = false;

// Load preloaded data from JSON file
async function loadPreloadedData() {
  if (preloadedDataCache) {
    return preloadedDataCache;
  }

  if (preloadedDataLoading) {
    // Wait for ongoing load
    while (preloadedDataLoading) {
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    return preloadedDataCache;
  }

  try {
    preloadedDataLoading = true;
    const response = await fetch('/preloaded-data.json');
    if (response.ok) {
      preloadedDataCache = await response.json();
      console.log('✅ Preloaded data loaded from file');
    } else {
      console.warn('⚠️ Preloaded data file not found, will use live data');
      preloadedDataCache = null;
    }
  } catch (error) {
    console.warn('⚠️ Failed to load preloaded data:', error.message);
    preloadedDataCache = null;
  } finally {
    preloadedDataLoading = false;
  }

  return preloadedDataCache;
}

// Get current data mode (will be set by context)
let currentDataMode = 'live';
export function setDataMode(mode) {
  currentDataMode = mode;
  if (mode === 'preloaded') {
    // Preload the data when switching to preloaded mode
    loadPreloadedData();
  }
}

export function getDataMode() {
  return currentDataMode;
}

// Helper to get preloaded data
function getPreloadedData() {
  return preloadedDataCache;
}

// API functions that support both modes
export const dataService = {
  async pingServer() {
    if (currentDataMode === 'preloaded') {
      // Ping always uses live mode
      const res = await axios.get(`${API_BASE}/ping`);
      return res.data;
    }
    const res = await axios.get(`${API_BASE}/ping`);
    return res.data;
  },

  async getHistoricalData(days = null, limit = null) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.historical) {
        // Return preloaded data, matching the structure
        return preloaded.historical;
      }
      // Fallback to live if preloaded data not available
      console.warn('Preloaded historical data not available, falling back to live');
    }
    
    const params = new URLSearchParams();
    if (days !== null) {
      params.append("days", days);
    } else if (limit !== null) {
      params.append("limit", limit);
    } else {
      params.append("days", 60);
    }
    const res = await axios.get(`${API_BASE}/historical?${params}`);
    return res.data;
  },

  async triggerIngestion(start, end) {
    // Ingestion always uses live mode (it's a write operation)
    const res = await axios.post(`${API_BASE}/ingest`, { start, end });
    return res.data;
  },

  async getForecast(horizon = 24) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.forecast) {
        // Return preloaded forecast (assuming 24h horizon was preloaded)
        if (horizon === 24) {
          return preloaded.forecast;
        }
        // For other horizons, fallback to live
        console.warn(`Preloaded forecast for horizon ${horizon} not available, falling back to live`);
      } else {
        console.warn('Preloaded forecast data not available, falling back to live');
      }
    }
    
    const res = await axios.post(`${API_BASE}/forecast`, { horizon });
    return res.data;
  },

  async getEvaluationHistory(modelType = null, limit = 50) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.monitoring) {
        // Try to find matching evaluation history
        if (limit <= 200) { // We preloaded 200
          if (modelType) {
            const key = `evaluation_history_${modelType}`;
            if (preloaded.monitoring[key]) {
              // Limit the results if needed
              const data = preloaded.monitoring[key];
              if (data.evaluations && Array.isArray(data.evaluations)) {
                return {
                  ...data,
                  evaluations: data.evaluations.slice(0, limit)
                };
              }
              return data;
            }
          } else if (preloaded.monitoring.evaluation_history_all) {
            const data = preloaded.monitoring.evaluation_history_all;
            if (data.evaluations && Array.isArray(data.evaluations)) {
              return {
                ...data,
                evaluations: data.evaluations.slice(0, limit)
              };
            }
            return data;
          }
        }
        console.warn('Preloaded evaluation history not available, falling back to live');
      }
    }
    
    const params = new URLSearchParams();
    if (modelType) params.append("model_type", modelType);
    params.append("limit", limit);
    const res = await axios.get(`${API_BASE}/evaluation/history?${params}`);
    return res.data;
  },

  async triggerEvaluation(daysBack = 7) {
    // Evaluation trigger always uses live mode (it's a write operation)
    const res = await axios.post(`${API_BASE}/evaluation/evaluate`, { days_back: daysBack });
    return res.data;
  },

  async triggerRetrospectiveEvaluation(days = 10, useGru = false) {
    // Retrospective evaluation always uses live mode (it's a write operation)
    const res = await axios.post(`${API_BASE}/evaluation/retrospective`, { days, use_gru: useGru });
    return res.data;
  },

  async getMonitoringMetrics(daysBack = 30, modelType = null) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.monitoring) {
        // Try to find matching metrics
        if (modelType) {
          const key = `metrics_${daysBack}`;
          if (preloaded.monitoring[key] && preloaded.monitoring[key][modelType]) {
            return preloaded.monitoring[key][modelType];
          }
        } else {
          const key = `metrics_${daysBack}_all`;
          if (preloaded.monitoring[key]) {
            return preloaded.monitoring[key];
          }
        }
        console.warn('Preloaded monitoring metrics not available, falling back to live');
      }
    }
    
    const params = new URLSearchParams();
    params.append("days_back", daysBack);
    if (modelType) params.append("model_type", modelType);
    const res = await axios.get(`${API_BASE}/monitoring/metrics?${params}`);
    return res.data;
  },

  async getRecentErrors(limit = 20, modelType = null) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.monitoring) {
        if (modelType) {
          if (preloaded.monitoring.recent_errors && preloaded.monitoring.recent_errors[modelType]) {
            return preloaded.monitoring.recent_errors[modelType];
          }
        } else if (preloaded.monitoring.recent_errors_all) {
          return preloaded.monitoring.recent_errors_all;
        }
        console.warn('Preloaded recent errors not available, falling back to live');
      }
    }
    
    const params = new URLSearchParams();
    params.append("limit", limit);
    if (modelType) params.append("model_type", modelType);
    const res = await axios.get(`${API_BASE}/monitoring/recent-errors?${params}`);
    return res.data;
  },

  async getPortfolioStatus(portfolioId = "default") {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.portfolio && preloaded.portfolio.status) {
        return preloaded.portfolio.status;
      }
      console.warn('Preloaded portfolio status not available, falling back to live');
    }
    
    const res = await axios.get(`${API_BASE}/portfolio/status?portfolio_id=${portfolioId}`);
    return res.data;
  },

  async getPortfolioPerformance(portfolioId = "default") {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.portfolio && preloaded.portfolio.performance) {
        return preloaded.portfolio.performance;
      }
      console.warn('Preloaded portfolio performance not available, falling back to live');
    }
    
    const res = await axios.get(`${API_BASE}/portfolio/performance?portfolio_id=${portfolioId}`);
    return res.data;
  },

  async getPortfolioHistory(portfolioId = "default", limit = 50) {
    if (currentDataMode === 'preloaded') {
      const preloaded = getPreloadedData();
      if (preloaded && preloaded.portfolio && preloaded.portfolio.history) {
        const data = preloaded.portfolio.history;
        if (data.transactions && Array.isArray(data.transactions)) {
          return {
            ...data,
            transactions: data.transactions.slice(0, limit)
          };
        }
        return data;
      }
      console.warn('Preloaded portfolio history not available, falling back to live');
    }
    
    const res = await axios.get(`${API_BASE}/portfolio/history?portfolio_id=${portfolioId}&limit=${limit}`);
    return res.data;
  },

  async initializePortfolio(initialCash = 10000, portfolioId = "default") {
    // Portfolio initialization always uses live mode (it's a write operation)
    const res = await axios.post(`${API_BASE}/portfolio/initialize?portfolio_id=${portfolioId}`, {
      initial_cash: initialCash
    });
    return res.data;
  },

  async buyBTC(amountBtc, price = null, portfolioId = "default") {
    // Trading operations always use live mode (they're write operations)
    const res = await axios.post(`${API_BASE}/portfolio/buy?portfolio_id=${portfolioId}`, {
      amount_btc: amountBtc,
      price: price
    });
    return res.data;
  },

  async sellBTC(amountBtc, price = null, portfolioId = "default") {
    // Trading operations always use live mode (they're write operations)
    const res = await axios.post(`${API_BASE}/portfolio/sell?portfolio_id=${portfolioId}`, {
      amount_btc: amountBtc,
      price: price
    });
    return res.data;
  },

  async executeStrategy(strategyType, strategyParams = {}, execute = false, portfolioId = "default") {
    // Strategy execution always uses live mode (it's a write operation)
    const res = await axios.post(`${API_BASE}/portfolio/strategy?portfolio_id=${portfolioId}`, {
      strategy_type: strategyType,
      strategy_params: strategyParams,
      execute: execute
    });
    return res.data;
  },
};

