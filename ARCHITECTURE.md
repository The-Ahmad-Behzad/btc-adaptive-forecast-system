# System Architecture

## Overview

The Bitcoin Forecast System implements an adaptive, continuously learning forecasting platform with portfolio management capabilities. The architecture follows a modular microservices pattern with clear separation of concerns.

## System Components

### 1. Data Layer

**Storage:**
- **MongoDB**: Primary database for all structured data
  - `btc_historical`: Historical price data
  - `btc_forecasts`: Forecast results
  - `predictions`: Prediction tracking for evaluation
  - `evaluation_metrics`: Performance metrics over time
  - `model_versions`: Model version metadata
  - `portfolios`: Portfolio state and transactions
  - `system_logs`: Structured application logs

**Data Flow:**
```
Yahoo Finance API → fin_data_builder.py → MongoDB (btc_historical)
                                                      ↓
                                            Models → Forecasts → Predictions
                                                      ↓
                                            Ground Truth → Evaluation → Metrics
```

### 2. Model Layer

**Base Models:**
- `BaseModel`: Abstract base class with common interface
  - `fit()`: Train model on historical data
  - `predict()`: Generate forecasts
  - `evaluate()`: Compute metrics
  - `save_version()`: Save model version

**Concrete Models:**
- **MovingAverageModel**: Simple rolling average
- **ARIMAModel**: ARIMA time series model
- **GRUForecaster**: Deep learning GRU network

**Advanced Models:**
- **AdaptiveEnsemble**: Dynamically weighted ensemble
  - Tracks model errors over time
  - Adjusts weights using exponential decay
  - Considers recent performance trends

- **ModelManager**: Version control system
  - Saves model checkpoints to filesystem
  - Stores metadata in MongoDB
  - Manages active model versions

- **RollingWindowTrainer**: Adaptive learning
  - Retrains models on rolling windows
  - Supports incremental updates

### 3. Service Layer

**Scheduler Service (`scheduler.py`):**
- Background scheduler using APScheduler
- Daily retraining jobs
- Event-driven retraining triggers
- Manages model update lifecycle

**Evaluator Service (`evaluator.py`):**
- Continuous evaluation of predictions
- Automatic metric computation (RMSE, MAE, MAPE)
- Links evaluations to model versions
- Updates model performance records

**Logger Service (`logger.py`):**
- Structured logging to MongoDB
- Event tracking (training, evaluation, trades)
- Queryable log history

### 4. API Layer

**Forecast API:**
- `POST /api/forecast`: Generate predictions
- Integrates all models
- Saves predictions for evaluation
- Links to model versions

**Evaluation API:**
- `POST /api/evaluation/evaluate`: Trigger evaluation
- `GET /api/evaluation/performance`: Get metrics
- `GET /api/evaluation/history`: Evaluation history

**Monitoring API:**
- `GET /api/monitoring/metrics`: Time-series metrics
- `GET /api/monitoring/model-performance`: Model comparison
- `GET /api/monitoring/recent-errors`: Error tracking
- `GET /api/monitoring/logs`: System logs
- `GET /api/monitoring/summary`: System health

**Portfolio API:**
- `GET /api/portfolio/status`: Current state
- `POST /api/portfolio/buy`: Execute buy
- `POST /api/portfolio/sell`: Execute sell
- `GET /api/portfolio/performance`: Metrics
- `POST /api/portfolio/strategy`: Execute strategy
- `GET /api/portfolio/history`: Transaction history

### 5. Strategy Layer

**Trading Strategies:**
- **BaselineStrategy**: Rule-based (buy/sell thresholds)
- **MomentumStrategy**: Price momentum-based
- **ModelStrategy**: Model prediction + confidence
- **UserDefinedStrategy**: Custom rules

### 6. Frontend Layer

**Components:**
- **CandlestickChart**: Enhanced with error overlays
- **MonitoringDashboard**: Performance visualization
- **PortfolioDashboard**: Portfolio status and metrics
- **TradingPanel**: Trading interface

## Data Flow Diagrams

### Forecast Generation Flow

```
User Request → Forecast API
                ↓
        Fetch Historical Data (MongoDB)
                ↓
    ┌───────────┴───────────┐
    ↓           ↓           ↓
MovingAvg   ARIMA     GRU Model
    ↓           ↓           ↓
    └───────────┴───────────┘
            ↓
    Adaptive Ensemble
    (Dynamic Weighting)
            ↓
        Ensemble Prediction
            ↓
    Save to MongoDB:
    - btc_forecasts
    - predictions (for evaluation)
            ↓
    Return to User
```

### Adaptive Learning Flow

```
New Data Arrives → Data Ingestion
        ↓
Trigger Retraining Check
        ↓
    ┌───────────┐
    │ Should    │
    │ Retrain?  │
    └─────┬─────┘
      Yes │
        ↓
Rolling Window Training
(Last N days of data)
        ↓
Train Models:
- MovingAverage
- ARIMA
- GRU (fine-tuning)
        ↓
Save Model Versions
(ModelManager)
        ↓
Update Ensemble Weights
(AdaptiveEnsemble)
        ↓
Activate New Versions
```

### Continuous Evaluation Flow

```
Prediction Made → Stored in 'predictions' collection
                            ↓
                    Ground Truth Arrives
                    (Historical data ingested)
                            ↓
                    Evaluation Trigger
                    (Automatic or Manual)
                            ↓
            ┌───────────────┴───────────────┐
            ↓                               ↓
    Fetch Prediction              Fetch Actual Price
            ↓                               ↓
            └───────────────┬───────────────┘
                            ↓
                Compute Metrics:
                - RMSE
                - MAE
                - MAPE
                            ↓
            Store in 'evaluation_metrics'
                            ↓
            Update Model Version Performance
                            ↓
            Update Adaptive Ensemble Weights
```

### Portfolio Trading Flow

```
User/Timer → Strategy Execution
        ↓
    Get Latest Forecast
        ↓
    ┌───────────────────┐
    │ Strategy Decision │
    └─────────┬─────────┘
        Buy │ Sell │ Hold
        ↓       ↓      ↓
    Execute Trade (if not Hold)
        ↓
    Update Portfolio State:
    - Cash
    - BTC Holdings
    - Transactions
        ↓
    Save to MongoDB
        ↓
    Calculate Metrics:
    - Returns
    - Volatility
    - Sharpe Ratio
        ↓
    Return Result
```

## Integration Points

### Auto-Triggering Mechanisms

1. **Data Ingestion → Retraining**
   - After new data ingestion, check if retraining needed
   - Trigger rolling window training
   - Update model versions

2. **Data Ingestion → Evaluation**
   - After new data, check for pending predictions
   - Automatically evaluate predictions with new ground truth
   - Update performance metrics

3. **Forecast Generation → Version Tracking**
   - Automatically save model versions used
   - Link predictions to model versions
   - Track ensemble weights

4. **Scheduled Jobs**
   - Daily retraining at configurable time
   - Periodic evaluation checks
   - Performance metric aggregation

## Performance Considerations

### Model Storage
- Model checkpoints stored on filesystem
- Metadata in MongoDB for fast queries
- Periodic cleanup of old versions

### Evaluation Performance
- Batch evaluation for multiple predictions
- Indexed queries on prediction dates
- Cached recent evaluations

### Scalability
- Stateless API design
- Background job processing
- MongoDB sharding for large datasets

## Security Considerations

- Input validation on all API endpoints
- Transaction validation (sufficient funds)
- Portfolio isolation by portfolio_id
- Error handling prevents data corruption

## Monitoring and Observability

### Metrics Tracked
- Model performance (RMSE, MAE, MAPE)
- Portfolio returns and volatility
- System health (errors, warnings)
- Training duration and success rate

### Logging
- Structured logs in MongoDB
- Queryable by event type, component, level
- Historical log retention

## Deployment Architecture

```
┌─────────────────────────────────────────┐
│         Docker Compose Stack            │
│                                         │
│  ┌──────────────┐  ┌──────────────┐   │
│  │   Frontend   │  │    Backend    │   │
│  │   (React)    │  │   (Flask)     │   │
│  │  Port 5173   │  │  Port 5000    │   │
│  └──────┬───────┘  └──────┬────────┘   │
│         │                 │            │
│         └────────┬────────┘            │
│                  │                      │
│         ┌────────▼────────┐            │
│         │    MongoDB      │            │
│         │   Port 27017    │            │
│         └─────────────────┘            │
│                                         │
│  Background Services:                  │
│  - APScheduler (Model Retraining)      │
│  - Evaluation Service                  │
└─────────────────────────────────────────┘
```

## Future Enhancements

1. **Real-time Updates**: WebSocket support for live updates
2. **Multi-asset**: Support multiple cryptocurrencies
3. **Advanced Strategies**: ML-based strategy selection
4. **Risk Management**: Stop-loss, position sizing
5. **Backtesting**: Historical strategy performance testing
6. **Model Selection**: Automatic model selection based on conditions




