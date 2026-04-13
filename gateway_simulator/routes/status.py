# gateway-simulator/routes/status.py

from fastapi import APIRouter, HTTPException
import logging

# ✅ FIXED import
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
# Get Transaction Status
# -----------------------------
@router.get("/status/{txn_id}")
def get_status(txn_id: str):
    try:
        txn = TXN_STORE.get(txn_id)

        if not txn:
            raise HTTPException(status_code=404, detail="Transaction not found")

        logging.info(f"📊 Status fetched for txn: {txn_id}")

        return {
            "txn_id": txn_id,
            "status": txn.get("status"),
            "details": txn
        }

    except HTTPException as e:
        raise e

    except Exception as e:
        logging.error(f"❌ Status API error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")