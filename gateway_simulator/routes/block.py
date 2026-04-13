# gateway-simulator/routes/block.py

from fastapi import APIRouter, HTTPException
import logging
from datetime import datetime

# ✅ FIXED imports (relative)
from ..failure_simulator import simulate_failure
from .hold import TXN_STORE

router = APIRouter()

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# -----------------------------
# Block Transaction
# -----------------------------
@router.post("/block")
def block_txn(data: dict):
    try:
        simulate_failure()

        # -------------------------
        # Validate input
        # -------------------------
        txn_id = data.get("txn_id")
        risk_score = data.get("risk_score")
        reason = data.get("reason")

        if not txn_id:
            raise HTTPException(status_code=400, detail="txn_id required")

        # -------------------------
        # Idempotency check
        # -------------------------
        existing = TXN_STORE.get(txn_id)

        if existing and existing.get("status") == "BLOCKED":
            logging.warning(f"⚠️ Txn already blocked: {txn_id}")
            return {
                "status": "BLOCKED",
                "message": "Already blocked",
                "txn_id": txn_id
            }

        # -------------------------
        # Store update
        # -------------------------
        TXN_STORE[txn_id] = {
            "status": "BLOCKED",
            "risk_score": risk_score,
            "reason": reason,
            "updated_at": datetime.utcnow().isoformat()
        }

        logging.info(f"🚨 Txn BLOCKED: {txn_id}")

        # -------------------------
        # Response
        # -------------------------
        return {
            "status": "BLOCKED",
            "reason_code": "FRAUD_DETECTED",
            "txn_id": txn_id
        }

    except HTTPException as e:
        raise e

    except Exception as e:
        logging.error(f"❌ Block API error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")