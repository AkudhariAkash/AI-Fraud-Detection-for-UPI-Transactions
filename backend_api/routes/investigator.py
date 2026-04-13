from fastapi import APIRouter, Query
import logging

from ..services.db_service import fetch_transaction_detail, fetch_transactions_history

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@router.get("/investigator/search")
def investigator_search(
    q: str | None = Query(default=None),
    device_id: str | None = Query(default=None),
    min_amount: float | None = Query(default=None),
    max_amount: float | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
):
    try:
        data = fetch_transactions_history(
            limit=limit,
            query_text=q,
            device_id=device_id,
            min_amount=min_amount,
            max_amount=max_amount,
        )
        return {"total": len(data), "data": data}
    except Exception as exc:
        logging.error(f"Investigator search error: {exc}")
        return {"total": 0, "data": []}


@router.get("/investigator/transactions/{txn_id}")
def investigator_transaction_detail(txn_id: str):
    try:
        detail = fetch_transaction_detail(txn_id)
        return detail or {"transaction": None, "timeline": [], "actions": []}
    except Exception as exc:
        logging.error(f"Investigator detail error: {exc}")
        return {"transaction": None, "timeline": [], "actions": []}
