import time
import logging
from datetime import datetime

# ✅ FIXED IMPORT (same folder)
from kafka_producer import send


# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config
# -----------------------------
MAX_RETRIES = 3
BASE_DELAY = 1  # seconds


# -----------------------------
# Success Checker
# -----------------------------
def is_success(response):
    """
    Generic success check for different response types
    """
    try:
        if response is None:
            return False

        # HTTP response
        if hasattr(response, "status_code"):
            return response.status_code == 200

        # Boolean response
        if isinstance(response, bool):
            return response

        # Dict response
        if isinstance(response, dict):
            return response.get("success", False)

        return False

    except Exception:
        return False


# -----------------------------
# Retry Wrapper
# -----------------------------
def retry_request(func, txn, topic_dlq):
    """
    Retry API/operation with exponential backoff + DLQ
    """

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = func(txn)

            if is_success(response):
                logging.info(f"✅ Success on attempt {attempt}")
                return True

            logging.warning(f"⚠️ Attempt {attempt} failed (invalid response)")

        except Exception as e:
            last_error = str(e)
            logging.error(f"❌ Attempt {attempt} error: {e}")

        # -------------------------
        # Exponential Backoff
        # -------------------------
        delay = BASE_DELAY * (2 ** (attempt - 1))
        logging.info(f"⏳ Retrying in {delay} sec...")
        time.sleep(delay)

    # -----------------------------
    # Send to DLQ
    # -----------------------------
    logging.error("🚨 Max retries reached → sending to DLQ")

    dlq_payload = {
        "original_txn": txn,
        "error": last_error,
        "retries": MAX_RETRIES,
        "timestamp": datetime.utcnow().isoformat(),
        "source": "alert_service"
    }

    try:
        send(topic_dlq, dlq_payload)
        logging.info("✅ Sent to DLQ")
    except Exception as e:
        logging.error(f"❌ DLQ send failed: {e}")

    return False