# backend/app.py
from flask import Flask, request
from flask_restful import Api
from backend.api.ping import Ping
from backend.api.historical import Historical
from backend.api.ingest import ingest_to_mongo

from flask_cors import CORS
from backend.api.forecast import Forecast
from backend.api.evaluation import Evaluation, ModelPerformance, EvaluationHistory, RetrospectiveEvaluation
from backend.api.monitoring import MonitoringMetrics, ModelPerformanceComparison, RecentErrors, SystemLogs, MonitoringSummary
from backend.services.scheduler import initialize_scheduler
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
api = Api(app)


# --- ROUTES ---
api.add_resource(Ping, "/api/ping")
api.add_resource(Historical, "/api/historical")
api.add_resource(Forecast, "/api/forecast")
api.add_resource(Evaluation, "/api/evaluation/evaluate")
api.add_resource(ModelPerformance, "/api/evaluation/performance")
api.add_resource(EvaluationHistory, "/api/evaluation/history")
api.add_resource(RetrospectiveEvaluation, "/api/evaluation/retrospective")

# Monitoring endpoints
api.add_resource(MonitoringMetrics, "/api/monitoring/metrics")
api.add_resource(ModelPerformanceComparison, "/api/monitoring/model-performance")
api.add_resource(RecentErrors, "/api/monitoring/recent-errors")
api.add_resource(SystemLogs, "/api/monitoring/logs")
api.add_resource(MonitoringSummary, "/api/monitoring/summary")

# Portfolio endpoints
from backend.api.portfolio import (
    PortfolioInitialize, PortfolioStatus, PortfolioBuy, PortfolioSell,
    PortfolioPerformance, PortfolioStrategy, PortfolioHistory
)

api.add_resource(PortfolioInitialize, "/api/portfolio/initialize")
api.add_resource(PortfolioStatus, "/api/portfolio/status")
api.add_resource(PortfolioBuy, "/api/portfolio/buy")
api.add_resource(PortfolioSell, "/api/portfolio/sell")
api.add_resource(PortfolioPerformance, "/api/portfolio/performance")
api.add_resource(PortfolioStrategy, "/api/portfolio/strategy")
api.add_resource(PortfolioHistory, "/api/portfolio/history")

# --- Ingestion Endpoint ---
@app.route("/api/ingest", methods=["POST"])
def trigger_ingestion():
    """
    POST /api/ingest
    Body: { "start": "YYYY-MM-DD", "end": "YYYY-MM-DD" }
    """
    import logging
    logger = logging.getLogger(__name__)
    
    data = request.get_json(force=True)
    start = data.get("start")
    end = data.get("end")
    if not (start and end):
        return {"error": "Missing 'start' or 'end' date"}, 400
    try:
        logger.info(f"Ingestion request: start={start}, end={end}")
        inserted = ingest_to_mongo(
            ticker="BTC-USD",
            start=start,
            end=end,
            out_csv=None
        )
        logger.info(f"Ingestion successful: {inserted} records")
        return {"status": "success", "inserted": inserted}, 200
    except Exception as e:
        logger.exception(f"Ingestion failed: {e}")
        import traceback
        error_details = traceback.format_exc()
        logger.error(f"Full traceback: {error_details}")
        return {"status": "error", "message": str(e), "details": error_details}, 500


# Initialize scheduler on startup
try:
    scheduler = initialize_scheduler(
        daily_retrain_hour=2,
        daily_retrain_minute=0,
        hourly_check=True
    )
    print("✅ Model retraining scheduler initialized")
except Exception as e:
    print(f"⚠️  Warning: Could not initialize scheduler: {e}")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

