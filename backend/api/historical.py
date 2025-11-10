from flask_restful import Resource
from flask import request
from backend.api.db import get_db
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

def serialize_datetime(obj):
    """Recursively convert all datetime objects in a data structure to ISO format strings."""
    if isinstance(obj, datetime):
        # Use ISO format for full datetime serialization (includes time)
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {key: serialize_datetime(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [serialize_datetime(item) for item in obj]
    else:
        return obj

class Historical(Resource):
    def get(self):
        """
        GET /api/historical
        Optional query params:
        - ?limit=15 (number of records)
        - ?days=60 (number of days from today, overrides limit if provided)
        Example: /api/historical?days=60 or /api/historical?limit=20
        """
        try:
            days = request.args.get("days", default=None, type=int)
            limit = request.args.get("limit", default=15, type=int)

            db = get_db()
            coll = db.get_collection("btc_historical")
            
            logger.info(f"Historical query: days={days}, limit={limit}")

            # If days parameter is provided, filter by date range
            if days is not None:
                # Calculate cutoff date as string (YYYY-MM-DD format)
                cutoff_date = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
                logger.info(f"Filtering by date >= {cutoff_date}")
                
                # Query using "Date" field (capital D) as stored by ingestion
                # String comparison works for YYYY-MM-DD format
                query = {"Date": {"$gte": cutoff_date}}
                cursor = coll.find(query, {"_id": 0}).sort("Date", -1)
            else:
                # Otherwise use limit
                logger.info(f"Using limit={limit}")
                cursor = coll.find({}, {"_id": 0}).sort("Date", -1).limit(limit)
            
            # Convert cursor to list - this is safe and doesn't use count()
            data = list(cursor)
            logger.info(f"Found {len(data)} records")

            if not data:
                logger.warning("No Bitcoin data found in database")
                return {"error": "No Bitcoin data found. Please run /api/ingest first."}, 404

            # Reverse to chronological order (oldest to newest) for chart display
            data.reverse()

            # Convert all datetime objects to strings for JSON serialization
            # This handles datetime objects in any field, not just "Date"
            data = serialize_datetime(data)

            logger.info(f"Returning {len(data)} records")
            return {"ticker": "BTC-USD", "count": len(data), "data": data}, 200
            
        except Exception as e:
            logger.exception(f"Error in historical endpoint: {e}")
            return {"error": f"Failed to retrieve historical data: {str(e)}"}, 500




