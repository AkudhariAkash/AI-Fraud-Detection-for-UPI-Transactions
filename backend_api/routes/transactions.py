# backend-api/routes/transactions.py

from fastapi import APIRouter, Query
import logging

# ✅ correct import
from ..services.cache import get_transactions
from ..services.db_service import fetch_transactions_history

router = APIRouter()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


@router.get("/transactions")
def get_transactions_api(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    sender: str = Query(None),
    min_amount: float = Query(None),
    max_amount: float = Query(None)
):
    try:
        txns = get_transactions()
        if not txns:
            txns = fetch_transactions_history(limit=max(limit + offset, 200))

        if sender:
            txns = [
                t for t in txns
                if t.get("sender") == sender or t.get("sender_vpa") == sender
            ]

        if min_amount is not None:
            txns = [t for t in txns if t.get("amount", 0) >= min_amount]

        if max_amount is not None:
            txns = [t for t in txns if t.get("amount", 0) <= max_amount]

        txns.sort(
            key=lambda x: x.get("timestamp", ""),
            reverse=True
        )

        total = len(txns)
        paginated = txns[offset:offset + limit]

        logging.info(
            f"📊 Transactions fetched | total={total} | returned={len(paginated)}"
        )

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "data": paginated
        }

    except Exception as e:
        logging.error(f"❌ Transactions API error: {e}")

        return {
            "total": 0,
            "data": []
        }
