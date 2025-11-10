// Script to preload all website data from backend and save to JSON
import axios from 'axios';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// API base URL - adjust if needed
const API_BASE = process.env.API_BASE || 'http://localhost:5000/api';

// Output file path
const OUTPUT_DIR = path.join(__dirname, '..', 'public');
const OUTPUT_FILE = path.join(OUTPUT_DIR, 'preloaded-data.json');

// Ensure output directory exists
if (!fs.existsSync(OUTPUT_DIR)) {
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
}

async function fetchWithErrorHandling(url, options = {}) {
  try {
    const response = await axios({
      url,
      method: options.method || 'GET',
      data: options.data,
      timeout: 60000, // 60 second timeout
    });
    return { success: true, data: response.data };
  } catch (error) {
    console.warn(`Warning: Failed to fetch ${url}:`, error.message);
    return { success: false, error: error.message, data: null };
  }
}

async function preloadAllData() {
  console.log('🚀 Starting data preload process...');
  console.log(`📡 API Base URL: ${API_BASE}`);
  
  const preloadedData = {
    metadata: {
      timestamp: new Date().toISOString(),
      version: '1.0',
    },
    historical: null,
    forecast: null,
    monitoring: {
      metrics_30: null,
      metrics_60: null,
      metrics_90: null,
      metrics_30_all: null,
      metrics_60_all: null,
      metrics_90_all: null,
      recent_errors: null,
      recent_errors_all: null,
      evaluation_history: null,
      evaluation_history_all: null,
      evaluation_history_arima: null,
      evaluation_history_gru: null,
      evaluation_history_moving_average: null,
      evaluation_history_ensemble: null,
    },
    portfolio: {
      status: null,
      performance: null,
      history: null,
    },
  };

  // 1. Fetch Historical Data (60 days)
  console.log('\n📊 Fetching historical data (60 days)...');
  const historicalResult = await fetchWithErrorHandling(`${API_BASE}/historical?days=60`);
  if (historicalResult.success) {
    preloadedData.historical = historicalResult.data;
    console.log('✅ Historical data loaded');
  } else {
    console.log('❌ Historical data failed');
  }

  // 2. Fetch Forecast Data (24h horizon)
  console.log('\n🔮 Fetching forecast data (24h horizon)...');
  const forecastResult = await fetchWithErrorHandling(`${API_BASE}/forecast`, {
    method: 'POST',
    data: { horizon: 24 },
  });
  if (forecastResult.success) {
    preloadedData.forecast = forecastResult.data;
    console.log('✅ Forecast data loaded');
  } else {
    console.log('❌ Forecast data failed');
  }

  // 3. Fetch Monitoring Metrics (30, 60, 90 days for all model types)
  console.log('\n📈 Fetching monitoring metrics...');
  const modelTypes = [null, 'arima', 'gru', 'moving_average', 'ensemble'];
  const daysBackOptions = [30, 60, 90];
  
  for (const daysBack of daysBackOptions) {
    for (const modelType of modelTypes) {
      const key = modelType 
        ? `metrics_${daysBack}_${modelType}` 
        : `metrics_${daysBack}_all`;
      const params = new URLSearchParams({ days_back: daysBack.toString() });
      if (modelType) params.append('model_type', modelType);
      
      const result = await fetchWithErrorHandling(`${API_BASE}/monitoring/metrics?${params}`);
      if (result.success) {
        if (modelType) {
          if (!preloadedData.monitoring[`metrics_${daysBack}`]) {
            preloadedData.monitoring[`metrics_${daysBack}`] = {};
          }
          preloadedData.monitoring[`metrics_${daysBack}`][modelType] = result.data;
        } else {
          preloadedData.monitoring[`metrics_${daysBack}_all`] = result.data;
        }
        console.log(`✅ Monitoring metrics (${daysBack} days${modelType ? `, ${modelType}` : ', all models'}) loaded`);
      }
    }
  }

  // 4. Fetch Recent Errors
  console.log('\n⚠️  Fetching recent errors...');
  for (const modelType of [null, 'arima', 'gru', 'moving_average', 'ensemble']) {
    const params = new URLSearchParams({ limit: '20' });
    if (modelType) params.append('model_type', modelType);
    
    const result = await fetchWithErrorHandling(`${API_BASE}/monitoring/recent-errors?${params}`);
    if (result.success) {
      if (modelType) {
        if (!preloadedData.monitoring.recent_errors) {
          preloadedData.monitoring.recent_errors = {};
        }
        preloadedData.monitoring.recent_errors[modelType] = result.data;
      } else {
        preloadedData.monitoring.recent_errors_all = result.data;
      }
      console.log(`✅ Recent errors${modelType ? ` (${modelType})` : ' (all)'} loaded`);
    }
  }

  // 5. Fetch Evaluation History (limit 200, for all model types)
  console.log('\n📋 Fetching evaluation history...');
  for (const modelType of [null, 'arima', 'gru', 'moving_average', 'ensemble']) {
    const params = new URLSearchParams({ limit: '200' });
    if (modelType) params.append('model_type', modelType);
    
    const result = await fetchWithErrorHandling(`${API_BASE}/evaluation/history?${params}`);
    if (result.success) {
      if (modelType) {
        preloadedData.monitoring[`evaluation_history_${modelType}`] = result.data;
      } else {
        preloadedData.monitoring.evaluation_history_all = result.data;
      }
      console.log(`✅ Evaluation history${modelType ? ` (${modelType})` : ' (all)'} loaded`);
    }
  }

  // 6. Fetch Portfolio Data
  console.log('\n💼 Fetching portfolio data...');
  
  // Portfolio Status
  const portfolioStatusResult = await fetchWithErrorHandling(`${API_BASE}/portfolio/status?portfolio_id=default`);
  if (portfolioStatusResult.success) {
    preloadedData.portfolio.status = portfolioStatusResult.data;
    console.log('✅ Portfolio status loaded');
  } else {
    console.log('❌ Portfolio status failed (portfolio may not be initialized)');
  }

  // Portfolio Performance
  const portfolioPerformanceResult = await fetchWithErrorHandling(`${API_BASE}/portfolio/performance?portfolio_id=default`);
  if (portfolioPerformanceResult.success) {
    preloadedData.portfolio.performance = portfolioPerformanceResult.data;
    console.log('✅ Portfolio performance loaded');
  } else {
    console.log('❌ Portfolio performance failed');
  }

  // Portfolio History
  const portfolioHistoryResult = await fetchWithErrorHandling(`${API_BASE}/portfolio/history?portfolio_id=default&limit=50`);
  if (portfolioHistoryResult.success) {
    preloadedData.portfolio.history = portfolioHistoryResult.data;
    console.log('✅ Portfolio history loaded');
  } else {
    console.log('❌ Portfolio history failed');
  }

  // Save to file
  console.log('\n💾 Saving preloaded data to file...');
  try {
    fs.writeFileSync(OUTPUT_FILE, JSON.stringify(preloadedData, null, 2), 'utf8');
    console.log(`✅ Data saved successfully to ${OUTPUT_FILE}`);
    console.log(`📦 File size: ${(fs.statSync(OUTPUT_FILE).size / 1024).toFixed(2)} KB`);
  } catch (error) {
    console.error('❌ Failed to save file:', error.message);
    process.exit(1);
  }

  console.log('\n✨ Preload process completed!');
  return preloadedData;
}

// Run the preload
preloadAllData()
  .then(() => {
    console.log('\n🎉 All done!');
    process.exit(0);
  })
  .catch((error) => {
    console.error('\n💥 Fatal error:', error);
    process.exit(1);
  });

