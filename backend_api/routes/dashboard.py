from fastapi import APIRouter
import logging

from ..services.db_service import fetch_alerts_enriched, fetch_dashboard_summary

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@router.get("/dashboard/summary")
def dashboard_summary():
    try:
        return fetch_dashboard_summary() or {
            "txns_per_second": 0,
            "alerts_last_hour": 0,
            "held_at_gateway": 0,
            "false_positive_rate": 0,
        }
    except Exception as exc:
        logging.error(f"Dashboard summary error: {exc}")
        return {
            "txns_per_second": 0,
            "alerts_last_hour": 0,
            "held_at_gateway": 0,
            "false_positive_rate": 0,
        }


@router.get("/dashboard/alerts")
def dashboard_alerts(limit: int = 100):
    try:
        data = fetch_alerts_enriched(limit=limit)
        return {"total": len(data), "data": data}
    except Exception as exc:
        logging.error(f"Dashboard alerts error: {exc}")
        return {"total": 0, "data": []}
