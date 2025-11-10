# Bitcoin Forecast System - Assignment 3

## Adaptive and Continuous Learning for Forecasting

This project extends the Bitcoin forecasting system from Assignment 2 with adaptive learning mechanisms, continuous evaluation, monitoring, and portfolio management capabilities.

## Features

### Core Functionality
- **Multi-Model Forecasting**: Moving Average, ARIMA, and GRU neural network models
- **Ensemble Predictions**: Adaptive ensemble that dynamically weights models based on performance
- **Real-time Data Ingestion**: Automated data collection from Yahoo Finance

### Adaptive Learning (NEW)
- **Model Versioning**: Track and manage multiple versions of trained models
- **Scheduled Retraining**: Automatic daily retraining using rolling windows
- **Adaptive Ensemble**: Dynamic weighting based on recent model performance
- **Online Learning**: Fine-tuning support for GRU models

### Continuous Evaluation (NEW)
- **Automatic Evaluation**: Evaluate predictions when ground truth becomes available
- **Performance Metrics**: RMSE, MAE, MAPE tracking over time
- **Model Comparison**: Compare performance across different model versions

### Monitoring Dashboard (NEW)
- **Metrics Visualization**: Time-series charts of model performance
- **Error Tracking**: Recent prediction errors with detailed metrics
- **System Logs**: Structured logging for all system events

### Portfolio Management (NEW)
- **Simulated Trading**: Buy, sell, and hold operations
- **Trading Strategies**: Baseline, momentum, and model-based strategies
- **Performance Metrics**: Returns, volatility, and Sharpe ratio calculation
- **Portfolio Dashboard**: Real-time portfolio value tracking

## Project Structure

```
A03/bitcoin-forecast/
├── backend/
│   ├── api/              # REST API endpoints
│   │   ├── forecast.py   # Forecast generation
│   │   ├── evaluation.py # Evaluation endpoints
│   │   ├── monitoring.py # Monitoring dashboard APIs
│   │   ├── portfolio.py  # Portfolio management APIs
│   │   └── ...
│   ├── models/           # Forecasting models
│   │   ├── base_model.py
│   │   ├── moving_average.py
│   │   ├── arima_model.py
│   │   ├── gru_model.py
│   │   ├── adaptive_ensemble.py  # Adaptive ensemble weighting
│   │   ├── adaptive_learning.py  # Rolling window training
│   │   ├── model_manager.py      # Model versioning
│   │   └── portfolio.py          # Portfolio model
│   ├── services/         # Background services
│   │   ├── scheduler.py  # Scheduled retraining
│   │   ├── evaluator.py # Continuous evaluation
│   │   └── logger.py    # Structured logging
│   ├── strategies/       # Trading strategies
│   │   ├── baseline_strategy.py
│   │   └── model_strategy.py
│   └── app.py           # Flask application
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── CandlestickChart.jsx      # Enhanced with error overlays
│       │   ├── MonitoringDashboard.jsx   # Monitoring UI
│       │   ├── PortfolioDashboard.jsx   # Portfolio UI
│       │   └── TradingPanel.jsx         # Trading interface
│       └── services/
│           └── api.js    # API client
├── tests/                # Test suite
└── docker-compose.yml   # Docker configuration
```

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+
- MongoDB (running locally or via Docker)
- Docker and Docker Compose (optional, for containerized setup only)

## Running Without Docker (Recommended for Development)

### Step 1: Install MongoDB

**Option A: Install MongoDB locally (Recommended)**
1. Download from [MongoDB Community Server](https://www.mongodb.com/try/download/community)
2. Run the installer and select "Install MongoDB as a Service"
3. MongoDB will start automatically as a Windows service
4. Verify: Run `mongosh` in command prompt - if it connects, you're good!
5. See [MONGODB_SETUP.md](MONGODB_SETUP.md) for detailed instructions

**Option B: Run MongoDB in Docker (Easiest if you have Docker)**
```bash
docker run -d -p 27017:27017 --name mongodb mongo:6.0
```

### Step 2: Backend Setup

1. **Install Python dependencies:**
```bash
# From the project root directory
pip install -r requirements.txt
```

2. **Configure environment variables:**
Create a `.env` file in the **project root** directory (same level as `requirements.txt`):
```
MONGO_URI=mongodb://localhost:27017/
MONGO_DB=bitcoin_forecast
```

3. **Run the backend:**
```bash
# From the project root directory
python -m backend.app
```
The API will be available at `http://localhost:5000`

### Step 3: Frontend Setup

1. **Install dependencies:**
```bash
cd frontend
npm install
```

2. **Start development server:**
```bash
npm run dev
```
The frontend will be available at `http://localhost:5173` (or your configured port)

### Quick Start - Single Command

**Easiest way (Windows):**
```cmd
run.bat
```

**Cross-platform (Python):**
```bash
python run.py
```

**Alternative scripts:**

Windows (Batch file):
```cmd
start-local.bat
```

Windows PowerShell:
```powershell
# If you get an execution policy error, run this first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then run the script:
.\start-local.ps1
```

Linux/Mac:
```bash
# Make the script executable (first time only):
chmod +x start-local.sh

# Run the script:
./start-local.sh
```

**Manual Start (3 separate terminals):**

Terminal 1 - MongoDB (if not running as service):
```bash
mongod
```

Terminal 2 - Backend:
```bash
python -m backend.app
```

Terminal 3 - Frontend:
```bash
cd frontend
npm run dev
```

### Docker Setup (Alternative - Full Containerization)

1. **Build and run with Docker Compose:**
```bash
docker-compose up --build
```

This will start:
- Backend API on port 5000
- Frontend on port 5173
- MongoDB on port 27017

## API Documentation

### Forecast Endpoints

#### Generate Forecast
```http
POST /api/forecast
Content-Type: application/json

{
  "horizon": 24
}
```

**Response:**
```json
{
  "message": "Forecast generated successfully",
  "horizon": 24,
  "predictions": {
    "moving_average": [51000, 51050, ...],
    "arima": [51200, 51250, ...],
    "gru": [51100, 51150, ...],
    "ensemble": [51100, 51150, ...]
  },
  "forecast_dates": ["2025-01-15T00:00:00", ...],
  "metrics": {...}
}
```

### Evaluation Endpoints

#### Evaluate Pending Predictions
```http
POST /api/evaluation/evaluate
Content-Type: application/json

{
  "days_back": 7
}
```

#### Get Model Performance
```http
GET /api/evaluation/performance?model_type=arima&days_back=30
```

#### Get Evaluation History
```http
GET /api/evaluation/history?model_type=ensemble&limit=50
```

### Monitoring Endpoints

#### Get Metrics Over Time
```http
GET /api/monitoring/metrics?days_back=30&model_type=ensemble
```

#### Model Performance Comparison
```http
GET /api/monitoring/model-performance?days_back=30
```

#### Recent Errors
```http
GET /api/monitoring/recent-errors?limit=20&model_type=arima
```

#### System Logs
```http
GET /api/monitoring/logs?event_type=model_training&limit=50
```

#### System Summary
```http
GET /api/monitoring/summary
```

### Portfolio Endpoints

#### Get Portfolio Status
```http
GET /api/portfolio/status?portfolio_id=default
```

#### Buy BTC
```http
POST /api/portfolio/buy?portfolio_id=default
Content-Type: application/json

{
  "amount_btc": 0.1,
  "price": 50000
}
```

#### Sell BTC
```http
POST /api/portfolio/sell?portfolio_id=default
Content-Type: application/json

{
  "amount_btc": 0.05,
  "price": 51000
}
```

#### Get Performance Metrics
```http
GET /api/portfolio/performance?portfolio_id=default
```

#### Execute Trading Strategy
```http
POST /api/portfolio/strategy?portfolio_id=default
Content-Type: application/json

{
  "strategy_type": "baseline",
  "strategy_params": {
    "buy_threshold": 0.02,
    "sell_threshold": -0.02
  },
  "execute": true
}
```

#### Transaction History
```http
GET /api/portfolio/history?portfolio_id=default&limit=50
```

## Usage Examples

### 1. Ingest Historical Data
```bash
curl -X POST http://localhost:5000/api/ingest \
  -H "Content-Type: application/json" \
  -d '{"start": "2024-01-01", "end": "2025-01-15"}'
```

### 2. Generate Forecast
```bash
curl -X POST http://localhost:5000/api/forecast \
  -H "Content-Type: application/json" \
  -d '{"horizon": 24}'
```

### 3. Execute Trading Strategy
```bash
curl -X POST http://localhost:5000/api/portfolio/strategy \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_type": "model",
    "strategy_params": {
      "confidence_threshold": 0.7,
      "min_prediction_change": 0.03
    },
    "execute": true
  }'
```

## Testing

Run the test suite:
```bash
# Run all tests
python -m pytest tests/

# Run specific test
python tests/test_evaluator.py
python tests/test_portfolio.py
python tests/test_adaptive_ensemble.py
```

## Architecture Overview

### Data Flow

1. **Data Ingestion**: Historical BTC data → MongoDB
2. **Model Training**: Historical data → Train models → Save versions
3. **Forecast Generation**: Models → Generate predictions → Store in DB
4. **Evaluation**: Ground truth arrives → Compare with predictions → Calculate metrics
5. **Adaptive Learning**: New data → Trigger retraining → Update ensemble weights
6. **Portfolio**: Forecasts → Strategy decision → Execute trade → Update portfolio

### Adaptive Learning Mechanisms

1. **Rolling Window Training**: Retrain models using last N days of data
2. **Scheduled Retraining**: Daily retraining at configurable time
3. **Fine-tuning**: GRU models support incremental updates
4. **Adaptive Ensemble**: Weights adjusted based on recent RMSE/MAE

### Continuous Evaluation

- Predictions stored with timestamps
- Automatic evaluation when ground truth available
- Metrics stored per model version
- Performance trends tracked over time

## Model Versioning

Models are versioned with:
- Version ID (timestamp + UUID)
- Training date
- Performance metrics (RMSE, MAE, MAPE)
- Model parameters
- Saved checkpoint path

Access via `ModelManager`:
```python
from backend.models.model_manager import ModelManager

manager = ModelManager()
version_id = model.save_version(performance_metrics={"rmse": 100.5})
model_v2 = manager.load_model(version_id)
```

## Configuration

### Scheduler Configuration
Edit `backend/app.py`:
```python
scheduler = initialize_scheduler(
    daily_retrain_hour=2,      # Retrain at 2 AM
    daily_retrain_minute=0,
    hourly_check=True          # Check for retraining every hour
)
```

### Adaptive Ensemble Configuration
Edit `backend/models/adaptive_ensemble.py`:
```python
ensemble = AdaptiveEnsemble(
    decay_factor=0.95,         # Higher = more weight to recent errors
    min_weight=0.05,           # Minimum model weight
    max_weight=0.70,           # Maximum model weight
    performance_window_days=30 # Days of history to consider
)
```

## Troubleshooting

### Docker Compose API Version Error (502 Bad Gateway)
If you encounter a `502 Bad Gateway` error when running `docker compose up`, this typically indicates a Docker Desktop API version compatibility issue on Windows. Try the following:

1. **Verify Docker Desktop is running:**
   - Check the Docker Desktop icon in the system tray
   - Ensure Docker Desktop is fully started (not just starting)

2. **Restart Docker Desktop:**
   - Right-click the Docker Desktop icon in the system tray
   - Select "Restart Docker Desktop"
   - Wait for Docker Desktop to fully restart before running `docker compose up` again

3. **Update Docker Desktop:**
   - Open Docker Desktop
   - Go to Settings → Software Updates
   - Check for and install any available updates

4. **Use Docker Compose v2:**
   - Ensure you're using `docker compose` (v2) instead of `docker-compose` (v1)
   - The `docker-compose.yml` file now includes `version: '3.8'` for compatibility

5. **Check Docker Desktop status:**
   ```bash
   docker info
   ```
   If this command fails, Docker Desktop may not be running properly.

### MongoDB Connection Issues
- Verify MongoDB is running: `docker ps` or `mongosh`
- Check `MONGO_URI` in `.env` file
- Ensure MongoDB is accessible at the configured URI

### Model Training Failures
- Verify sufficient historical data (>10 data points)
- Check data quality (no NaN/Inf values)
- Review logs in MongoDB `system_logs` collection

### Evaluation Not Running
- Ensure predictions exist in `predictions` collection
- Verify historical data exists for evaluation dates
- Check scheduler is running (should see logs on startup)

## Future Enhancements

- Real-time WebSocket updates for frontend
- Additional trading strategies
- Multi-asset portfolio support
- Advanced risk management
- Model selection based on market conditions
- Automated hyperparameter tuning

## License

Educational use only.

## Authors

Assignment 3 - Adaptive and Continuous Learning for Forecasting




