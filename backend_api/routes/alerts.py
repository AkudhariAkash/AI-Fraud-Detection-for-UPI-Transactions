# backend-api/routes/alerts.py

from fastapi import APIRouter, Query
import logging

# ✅ fixed import
from ..services.cache import get_alerts
from ..services.db_service import fetch_alerts_enriched

router = APIRouter()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


@router.get("/alerts")
def get_alerts_api(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    risk_tier: str = Query(None)
):
    try:
        alerts = get_alerts()
        if not alerts:
            alerts = fetch_alerts_enriched(limit=max(limit + offset, 100))

        # filter
        if risk_tier:
            alerts = [
                a for a in alerts
                if a.get("risk_tier") == risk_tier
            ]

        # sort
        alerts.sort(
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )

        total = len(alerts)
        paginated = alerts[offset:offset + limit]

        logging.info(
            f"📊 Alerts fetched | total={total} | returned={len(paginated)}"
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": paginated
        }

    except Exception as e:
        logging.error(f"❌ Alerts API error: {e}")
        return {
            "total": 0,
            "data": []
        }
