// frontend/src/services/api.js
// API service that uses dataService to support both live and preloaded modes
import { dataService } from "./dataService";

// Re-export all functions from dataService for backward compatibility
export const pingServer = dataService.pingServer;
export const getHistoricalData = dataService.getHistoricalData;
export const triggerIngestion = dataService.triggerIngestion;
export const getForecast = dataService.getForecast;
export const getEvaluationHistory = dataService.getEvaluationHistory;
export const triggerEvaluation = dataService.triggerEvaluation;
export const triggerRetrospectiveEvaluation = dataService.triggerRetrospectiveEvaluation;
export const getMonitoringMetrics = dataService.getMonitoringMetrics;
export const getRecentErrors = dataService.getRecentErrors;
export const getPortfolioStatus = dataService.getPortfolioStatus;
export const getPortfolioPerformance = dataService.getPortfolioPerformance;
export const getPortfolioHistory = dataService.getPortfolioHistory;
export const initializePortfolio = dataService.initializePortfolio;
export const buyBTC = dataService.buyBTC;
export const sellBTC = dataService.sellBTC;
export const executeStrategy = dataService.executeStrategy;

// Export setDataMode for use by context
export { setDataMode } from "./dataService";

