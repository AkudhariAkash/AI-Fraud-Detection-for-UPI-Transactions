from fastapi import APIRouter
from pydantic import BaseModel
import logging

from ..services.db_service import insert_analyst_action

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


class AnalystActionPayload(BaseModel):
    txn_id: str
    action: str
    notes: str = ""


@router.post("/analyst/actions")
def analyst_action(payload: AnalystActionPayload):
    try:
        insert_analyst_action(payload.txn_id, payload.action, payload.notes)
        return {"status": "ok"}
    except Exception as exc:
        logging.error(f"Analyst action error: {exc}")
        return {"status": "error"}
