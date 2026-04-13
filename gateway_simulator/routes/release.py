# gateway-simulator/routes/release.py

from fastapi import APIRouter, HTTPException
from datetime import datetime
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
# Release Transaction
# -----------------------------
@router.post("/release")
def release_txn(data: dict):
    try:
        txn_id = data.get("txn_id")

        if not txn_id:
            raise HTTPException(status_code=400, detail="txn_id required")

        txn = TXN_STORE.get(txn_id)

        if not txn:
            raise HTTPException(status_code=404, detail="Transaction not found")

        status = txn.get("status")

        # -------------------------
        # Validate state
        # -------------------------
        if status == "BLOCKED":
            logging.warning(f"⚠️ Cannot release BLOCKED txn: {txn_id}")
            return {
                "status": "BLOCKED",
                "message": "Cannot release blocked transaction",
                "txn_id": txn_id
            }

        if status == "RELEASED":
            logging.info(f"🔁 Already released: {txn_id}")
            return {
                "status": "RELEASED",
                "message": "Already released",
                "txn_id": txn_id
            }

        if status != "HELD":
            logging.warning(f"⚠️ Invalid state for release: {txn_id}")
            raise HTTPException(
                status_code=400,
                detail=f"Cannot release transaction with status {status}"
            )

        # -------------------------
        # Check expiry
        # -------------------------
        expiry_str = txn.get("hold_expires_at")

        if expiry_str:
            expiry_time = datetime.fromisoformat(expiry_str)

            if datetime.utcnow() > expiry_time:
                logging.warning(f"⏳ Hold expired for txn: {txn_id}")

        # -------------------------
        # Update state
        # -------------------------
        txn["status"] = "RELEASED"
        txn["updated_at"] = datetime.utcnow().isoformat()

        logging.info(f"✅ Txn RELEASED: {txn_id}")

        # -------------------------
        # Response
        # -------------------------
        return {
            "status": "RELEASED",
            "txn_id": txn_id
        }

    except HTTPException as e:
        raise e

    except Exception as e:
        logging.error(f"❌ Release API error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")