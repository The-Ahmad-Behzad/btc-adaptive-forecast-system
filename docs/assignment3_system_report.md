# Assignment 3 System Report — Adaptive Forecasting Platform

> **Purpose**: Provide a single, self-contained reference for how every major module in the Assignment 3 codebase works, why each exists, and how to validate the behaviour using CLI commands. Each testing section lists what to run, what you should expect to see, and common issues plus workarounds.

> **Codebase**: `A03/bitcoin-forecast/`

---

## Table of Contents
1. [Overview](#overview)
2. [Module A — Data Ingestion & Feature Builder](#module-a)
3. [Module B — Adaptive Forecasting & Model Lifecycle](#module-b)
4. [Module C — Continuous Evaluation & Monitoring](#module-c)
5. [Module D — Portfolio Management & Trading Strategies](#module-d)
6. [Module E — Frontend Visualisation & User Experience](#module-e)
7. [Module F — Architecture, Automation & Tooling](#module-f)
8. [Summary of Verification Coverage](#summary)

---

## Overview <a name="overview"></a>
Assignment 3 requires a forecasting system that can ingest data continuously, retrain models, evaluate accuracy, visualise results, and drive a simulated portfolio. The repository meets these requirements via:

- **Automated ingestion pipeline** (Yahoo Finance → MongoDB) that also triggers evaluation and retraining hooks.
- **Model stack** combining statistical (Moving Average, ARIMA) and neural (GRU) techniques managed by a scheduler.
- **Adaptive weighting** of models based on recent performance, with full model version tracking.
- **Monitoring layer** that exposes quantifiable metrics via REST APIs and feeds the UI.
- **Portfolio subsystem** capable of executing manual and strategy-driven trades, logging every action.
- **React frontend** presenting candlestick forecasts with error overlays, performance dashboards, and trading controls.
- **Dockerised deployment** plus automated tests and logging utilities.

The following sections detail each module, key implementation files, verification steps (command + expected output), and common errors.

---

## Module A — Data Ingestion & Feature Builder <a name="module-a"></a>

### What it does
- **Source**: `backend/api/ingest.py`, `backend/data/fin_data_builder.py`
- Fetches BTC-USD prices and engineered features (moving averages, volatility, sentiment placeholders).
- Validates schema, normalises records, upserts into MongoDB (`btc_historical`).
- After ingesting, it triggers automatic evaluation (`auto_evaluate_predictions`) and (if needed) the scheduler’s retraining flow.

### Key functions/classes
| File | Component | Purpose |
|------|-----------|---------|
| `backend/data/fin_data_builder.py` | `build_dataset` | Pulls raw prices/news, computes indicators required by downstream models. |
| `backend/api/ingest.py` | `ingest_to_mongo` | Orchestrates data pull → validate → upsert → triggers evaluation/retraining. |
| `backend/api/ingest.py` | CLI handler | Allows ingesting large ranges via command line scripts or Docker jobs. |

### Testing & expected output
1. **REST ingestion**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri http://localhost:5000/api/ingest `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"start":"2025-01-01","end":"2025-01-15"}'
   ```
   - **Expected**: JSON table with `inserted` count and `status: success`.
   - **Meaning**: Data reached MongoDB and schema validation passed.

2. **Collection count check**
   ```powershell
   docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.btc_historical.countDocuments()'
   ```
   - **Expected**: Integer ≥ number of rows you just ingested.
   - **Meaning**: Ingestion pipeline is populating persistent storage.

### Common errors & fixes
| Error | Cause | Workaround |
|-------|-------|------------|
| `No price data returned for BTC-USD` | Requested date range has no data (API downtime or future date). | Retry with an earlier end date; confirm Yahoo Finance availability. |
| `Missing required dataset columns` | `build_dataset` schema changed or `fin_data_builder.py` not returning all fields. | Re-run feature builder tests, ensure REQUIRED_COLUMNS list matches dataset columns. |
| `Cannot connect to MongoDB` | Wrong `MONGO_URI` or Docker container not running. | Check `docker ps`, ensure `bitcoin-forecast-mongo-1` is healthy, verify `.env` has correct URI. |

---

## Module B — Adaptive Forecasting & Model Lifecycle <a name="module-b"></a>

### What it does
- **Source**: `backend/models/*.py`, `backend/services/scheduler.py`, `backend/api/forecast.py`
- Forecast endpoint loads latest data, fits models, and saves forecasts plus model versions.
- **Adaptive components**:
  - `RollingWindowTrainer` retrains models on sliding windows.
  - `IncrementalUpdater` applies quick updates.
  - `ModelManager` stores artefacts under `backend/models/checkpoints/` and logs to `model_versions` collection.
  - `AdaptiveEnsemble` weights models based on evaluation metrics.
- Scheduler runs in the backend container, scheduling daily retraining and hourly “new data” checks.

### Key functions/classes
| File | Component | Purpose |
|------|-----------|---------|
| `backend/api/forecast.py` | `Forecast.post` | Performs end-to-end forecast, saves predictions & versions. |
| `backend/models/adaptive_learning.py` | `RollingWindowTrainer`, `IncrementalUpdater` | Provide rolling retraining and online updates. |
| `backend/services/scheduler.py` | `ModelRetrainingScheduler` | Periodically retrains all models using recent data. |
| `backend/models/model_manager.py` | `ModelManager` | Saves/loads model checkpoints, tracks metadata, activates versions. |
| `backend/models/adaptive_ensemble.py` | `AdaptiveEnsemble` | Dynamically weights predictions based on decayed RMSE/MAE/MAPE. |

### Testing & expected output
1. **Generate forecast**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri http://localhost:5000/api/forecast `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"horizon":24}'
   ```
   - **Expected**: JSON with `message: Forecast generated successfully` and a `prediction_id` (store this for evaluation testing).
   - **Meaning**: Models trained successfully and forecast stored in `btc_forecasts` and `predictions`.

2. **Inspect saved model versions**
   ```powershell
   docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.model_versions.find({}, {_id:0, model_type:1, version_id:1, training_date:1}).sort({training_date:-1}).limit(3)'
   ```
   - **Expected**: Entries for `moving_average`, `arima`, and `gru` with recent `training_date` timestamps.
   - **Meaning**: Each forecast created trackable model artefacts.

3. **Force a rolling retrain**
   ```powershell
   docker compose exec backend python -c "from backend.services.scheduler import get_scheduler; scheduler = get_scheduler(); scheduler.retrain_all_models(model_types=['moving_average','arima','gru'], window_days=90); print('Retrain complete')"
   ```
   - **Expected**: TensorFlow CPU warnings (safe to ignore) followed by `Retrain complete`.
   - **Meaning**: Scheduler executed `RollingWindowTrainer`, saved new versions, and activated them.

4. **Check retraining metadata**
   ```powershell
   docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval "db.model_versions.find({version_id:'<LATEST_VERSION_ID>'}).pretty()"
   ```
   - **Expected**: Document containing `retraining_method: 'scheduled'` and `window_days: 90`.
   - **Meaning**: Rolling retrain path is annotated for audits.

### Common errors & fixes
| Error | Cause | Workaround |
|-------|-------|------------|
| `No historical data available` when calling forecast | `btc_historical` empty or date parsing error. | Run ingestion first; verify `Date` field is ISO string as expected. |
| TensorFlow `cuInit` warnings | GPU drivers not present. | Safe to ignore on CPU-only machines. |
| GRU fine-tune raises `Model must be fitted before fine-tuning` | Attempted to fine-tune a fresh instance. | Call `fit` once before the incremental update. |
| Forecast returns `use_gru: False` | TensorFlow package missing or import failed. | Check `requirements.txt` install; ensure container has necessary dependencies. |

---

## Module C — Continuous Evaluation & Monitoring <a name="module-c"></a>

### What it does
- **Source**: `backend/api/evaluation.py`, `backend/api/monitoring.py`, `backend/services/evaluator.py`, `backend/services/logger.py`
- Automatically evaluates predictions once ground truth is available, storing metrics into `evaluation_metrics` collection.
- Monitoring endpoints expose trend data, recent errors, system logs, and overall health for dashboards.
- Adaptive ensemble queries these metrics to adjust weights.

### Key functions/classes
| File | Component | Purpose |
|------|-----------|---------|
| `backend/services/evaluator.py` | `PredictionEvaluator` | Matches predictions with actual prices, computes RMSE/MAE/MAPE, writes metrics. |
| `backend/api/evaluation.py` | `Evaluation`, `ModelPerformance`, `EvaluationHistory`, `RetrospectiveEvaluation` | Manual triggers, summary queries, and bulk retrospective evaluation runner. |
| `backend/api/monitoring.py` | `MonitoringMetrics`, `ModelPerformanceComparison`, `RecentErrors`, `MonitoringSummary`, `SystemLogs` | REST APIs feeding the monitoring UI. |
| `backend/services/logger.py` | `StructuredLogger` | Collects structured JSON logs for training events, strategies, etc. |

### Testing & expected output
1. **Manual evaluation of all pending forecasts**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri http://localhost:5000/api/evaluation/evaluate `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"days_back":7}'
   ```
   - **Expected**: `status: success`, numeric counts for `evaluated` and `pending` (pending may remain if ground truth not yet available).
   - **Meaning**: Evaluator scanned recent predictions and produced metrics where possible.

2. **Evaluate a specific forecast**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri http://localhost:5000/api/evaluation/evaluate `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"prediction_id":"<prediction_id_from_forecast>"}'
   ```
   - **Expected**: Either metrics object or `{status:"no_ground_truth"}` if the forecast horizon is in the future.
   - **Meaning**: Confirms graceful handling of delayed ground truth.

3. **Fetch metrics for monitoring charts**
   ```powershell
   Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/metrics?days_back=30"
   ```
   - **Expected**: JSON array where each element contains `date`, `rmse`, `mae`, `mape`, `evaluation_count`.
   - **Meaning**: Monitoring dashboard can plot accuracy over time.

4. **Inspect system summary**
   ```powershell
   Invoke-RestMethod -Method Get http://localhost:5000/api/monitoring/summary
   ```
   - **Expected**: Summary JSON (pending evaluations, recent performance, model version counts, error totals). `system_status` should be `healthy` if no recent error spikes.
   - **Meaning**: Backend is aggregating health metrics correctly.

### Common errors & fixes
| Error | Cause | Workaround |
|-------|-------|------------|
| `no_ground_truth` | Forecast horizon has not elapsed yet. | Wait until the predicted period is in the past, then re-run evaluation. |
| Monitoring metrics empty | No evaluations performed yet. | Ingest more data and run evaluation; ensure forecast predictions exist. |
| Logger returns empty logs | Logging level or event type filter too narrow. | Re-run without filters or increase log verbosity in `.env` / logger config. |

---

## Module D — Portfolio Management & Trading Strategies <a name="module-d"></a>

### What it does
- **Source**: `backend/models/portfolio.py`, `backend/api/portfolio.py`, `backend/strategies/*.py`
- Manages a simulated BTC portfolio, supporting manual trades and strategy-based decisions.
- Keeps transaction history, calculates performance metrics, integrates with forecast predictions, and logs actions.

### Key functions/classes
| File | Component | Purpose |
|------|-----------|---------|
| `backend/models/portfolio.py` | `Portfolio` | Core class managing cash, BTC holdings, trades, valuation, and metrics. |
| `backend/api/portfolio.py` | REST resources (`PortfolioInitialize`, `PortfolioStatus`, `PortfolioBuy`, `PortfolioSell`, `PortfolioPerformance`, `PortfolioStrategy`, `PortfolioHistory`) | Expose portfolio operations and statistics. |
| `backend/strategies/baseline_strategy.py` & `model_strategy.py` | `BaselineStrategy`, `MomentumStrategy`, `ModelStrategy`, `UserDefinedStrategy` | Encapsulate rule sets for automated trading decisions. |
| `backend/services/logger.py` | Logging support for trade events (for audit and monitoring UI). |

### Testing & expected output
1. **Initialise portfolio**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri "http://localhost:5000/api/portfolio/initialize?portfolio_id=test" `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"initial_cash":10000}'
   ```
   - **Expected**: `{status:"success", portfolio_id:"test", initial_cash:10000}`
   - **Meaning**: Portfolio document created in MongoDB (collection `portfolios`).

2. **Check status**
   ```powershell
   Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=test"
   ```
   - **Expected**: JSON with `cash`, `btc_holdings`, `current_btc_price`, `total_value` fields.
   - **Meaning**: Portfolio can retrieve market price and compute holdings.

3. **Execute a manual buy**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri "http://localhost:5000/api/portfolio/buy?portfolio_id=test" `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"amount_btc":0.01}'
   ```
   - **Expected**: Trade receipt containing transaction price, updated cash & holdings.
   - **Meaning**: Portfolio debits cash, updates BTC holdings, and logs event.

4. **Run a strategy decision (no auto-execute)**
   ```powershell
   Invoke-RestMethod -Method Post `
     -Uri "http://localhost:5000/api/portfolio/strategy?portfolio_id=test" `
     -Headers @{"Content-Type"="application/json"} `
     -Body '{"strategy_type":"baseline","execute":false}'
   ```
   - **Expected**: `decision` object (buy/sell/hold) with `reason`. Execution flag false.
   - **Meaning**: Strategy accessed latest forecast and portfolio stats to form a decision.

5. **Get performance metrics**
   ```powershell
   Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/performance?portfolio_id=test"
   ```
   - **Expected**: Fields like `returns`, `volatility`, `sharpe_ratio` once enough history exists.

### Common errors & fixes
| Error | Cause | Workaround |
|-------|-------|------------|
| `Portfolio already exists` on init | Attempted to reinitialise same ID. | Use a different `portfolio_id` or add a reset endpoint (if desired). |
| `Amount must be positive` | Provided `amount_btc <= 0`. | Validate inputs before posting. |
| `Insufficient funds` on buy or sell | Order size exceeds cash or holdings. | Inspect `PortfolioStatus` to confirm available resources. |
| Strategy `hold` due to `no_price_history` | Not enough historical candles to compute momentum. | Ingest more data or adjust `days_back` limit. |

---

## Module E — Frontend Visualisation & User Experience <a name="module-e"></a>

### What it does
- **Source**: `frontend/src/App.jsx`, `frontend/src/components/*`
- Provides three main tabs:
  - **Forecast**: Candlestick chart with forecast overlays and error markers, manual refresh/forecast buttons, horizon selector.
  - **Monitoring**: Displays metrics trends, evaluation summaries, recent errors (backed by monitoring APIs).
  - **Portfolio**: Shows portfolio KPIs, trading forms, strategy controls, and transaction history.
- Uses TailwindCSS for styling (`tailwind.config.js`, `postcss.config.js`).

### Key components
| File | Component | Role |
|------|-----------|------|
| `frontend/src/App.jsx` | Root layout with sidebar, header, tab navigation, API integration. |
| `components/CandlestickChart.jsx` | Plotly chart for historical prices, forecasts, and error overlays (pulls evaluation history). |
| `components/MonitoringDashboard.jsx` | Queries monitoring endpoints to render performance charts and tables. |
| `components/PortfolioDashboard.jsx` + `TradingPanel.jsx` | Show portfolio KPIs, charts, transaction table, buy/sell controls fed by portfolio APIs. |
| `components/HorizonSelector.jsx` | Quick buttons to change forecast horizon. |
| `components/Sidebar.jsx` | Navigation + branding, consistent UI across tabs.

### Testing & expected output
1. **Start frontend (if not already running)**
   ```powershell
   npm install   # (first run only)
   npm run dev   # Or use docker compose up to run the frontend container
   ```
   - **Expected**: Vite dev server on `http://localhost:5173` (or container-mapped port).
   - **Meaning**: React app builds successfully.

2. **Verify Forecast tab**
   - Refresh data button triggers `/api/ingest`; forecast button calls `/api/forecast`.
   - **Expected**: Candlestick chart shows most recent 100 data points; lines for MA/ARIMA/GRU/Ensemble overlays; error dots appear once evaluation exists.

3. **Verify Monitoring tab**
   - Charts populate using `/api/monitoring/metrics` & `/api/monitoring/model-performance`.
   - **Expected**: If evaluation metrics exist, graphs show RMSE/MAE trends and tables list recent errors.

4. **Verify Portfolio tab**
   - Initialising/refreshing state displays cards for cash, BTC holdings, value, and price.
   - **Expected**: Transaction table updates after buy/sell; strategy panel demonstrates decisions.

### Common errors & fixes
| Issue | Cause | Workaround |
|-------|-------|------------|
| Blank chart saying “No data available” | `/api/forecast` not called or historical data missing. | Use Refresh Data, ensure backend and Mongo are running. |
| CORS errors | Frontend hitting wrong backend URL. | Check `frontend/src/services/api.js` base URL; ensure proxies or Docker networking configured. |
| Tailwind classes not applied | Missing `postcss.config.js` or dev server restart. | Confirm `postcss.config.js` exists (created earlier) and restart Vite. |

---

## Module F — Architecture, Automation & Tooling <a name="module-f"></a>

### What it provides
- **Docker Compose** (`docker-compose.yml`) orchestrates backend, frontend, MongoDB.
- **Backend scheduler** initialises on startup (`backend/app.py`) to run daily retraining & hourly checks.
- **Structured logging** via `backend/services/logger.py` feeds monitoring UI.
- **Automated tests** under `tests/` validate ensembles, adaptive learning logic, evaluator, and portfolio.
- **Helper scripts** (`run.py`, `start-local.sh`) streamline local development.

### Testing & expected output
1. **Container health check**
   ```powershell
   docker ps
   ```
   - **Expected**: Three containers: frontend, backend, mongo. Backend log prints `✅ Model retraining scheduler initialized` on start.

2. **Run unit tests**
   ```powershell
   pip install -r requirements.txt  # if running outside Docker
   pytest tests
   ```
   - **Expected**: All tests pass (`tests/test_adaptive_learning.py`, `test_model_manager.py`, etc.).
   - **Meaning**: Core adaptive components behave as expected.

3. **Check scheduler configuration**
   - Inspect environment variables in `.env` or `docker-compose.yml` to adjust retrain timing.
   - **Expected**: `initialize_scheduler` called in `backend/app.py` w/ desired hour/minute.

### Common errors & fixes
| Issue | Cause | Workaround |
|-------|-------|------------|
| Backend container crashes on startup | Missing `.env` or invalid Mongo connection string. | Copy `.env.example`, populate `MONGO_URI`, restart `docker compose up`. |
| Scheduler not retraining | APScheduler job not firing (time mismatch or container clock). | Confirm container time zone or adjust schedule to near future for testing. |
| Tests failing due to missing TensorFlow | Dependencies not installed in environment. | Use provided Docker setup or install packages from `requirements.txt`. |

---

## Summary of Verification Coverage <a name="summary"></a>

| Module | Key Evidence Collected | Confidence |
|--------|------------------------|------------|
| Data Ingestion | REST ingestion success + Mongo row counts | ✅ High |
| Adaptive Forecasting | Forecast responses, model version docs, retraining metadata | ✅ High |
| Evaluation & Monitoring | Evaluation responses, monitoring summaries, metrics listings | ✅ Medium (pending ground truth for fresh forecasts) |
| Portfolio Management | Init/status/trade endpoints tested on sample portfolio | ✅ High |
| Frontend Visualisation | Manual verification of tabs once backend data present | ✅ Medium (UI depends on backend availability) |
| Architecture & Tooling | Docker compose status, scheduler logs, pytest suite | ✅ High |

The system fulfils Assignment 3’s requirements across adaptive learning, continuous monitoring, portfolio integration, and engineering robustness. The testing guidance above can be rerun by any developer to confirm functionality or to diagnose common issues encountered during development or deployment.

---

**End of report**

