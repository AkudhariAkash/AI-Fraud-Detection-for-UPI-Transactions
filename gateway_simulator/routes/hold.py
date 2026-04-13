# gateway-simulator/routes/hold.py

from fastapi import APIRouter, HTTPException
from datetime import datetime, timedelta

# ✅ FIXED IMPORT (parent folder)
from ..failure_simulator import simulate_failure

router = APIRouter()

# in-memory store (shared)
TXN_STORE = {}


@router.post("/hold")
def hold_txn(data: dict):
    # simulate random gateway failure
    simulate_failure()

    # ✅ validation (important for production-style code)
    if "txn_id" not in data:
        raise HTTPException(status_code=400, detail="txn_id is required")

    txn_id = data["txn_id"]

    hold_until = datetime.utcnow() + timedelta(minutes=30)

    TXN_STORE[txn_id] = {
        "status": "HELD",
        "risk_score": data.get("risk_score", 0),
        "reason": data.get("reason", "N/A"),
        "hold_expires_at": hold_until.isoformat()
    }

    return {
        "txn_id": txn_id,
        "status": "HELD",
        "hold_expires_at": hold_until.isoformat()
    }