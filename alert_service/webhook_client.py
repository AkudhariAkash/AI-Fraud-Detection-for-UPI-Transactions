import requests
import logging
import os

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
GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8001")
TIMEOUT = 3

# ✅ Reuse session (performance)
session = requests.Session()


# -----------------------------
# Common Sender
# -----------------------------
def _send_request(endpoint, txn):
    try:
        url = f"{GATEWAY_URL}/api/v1/{endpoint}"

        payload = {
            "txn_id": txn.get("txn_id"),
            "risk_score": float(txn.get("ensemble_score", 0.0)),
            "reason": txn.get("risk_tier", "unknown")
        }

        response = session.post(url, json=payload, timeout=TIMEOUT)

        # -------------------------
        # Validate response
        # -------------------------
        if response.status_code == 200:
            logging.info(f"✅ {endpoint.upper()} success | txn={payload['txn_id']}")
            return response

        else:
            logging.warning(
                f"⚠️ {endpoint.upper()} failed | status={response.status_code} | txn={payload['txn_id']}"
            )
            return response

    except requests.exceptions.Timeout:
        logging.error(f"⏳ {endpoint.upper()} timeout | txn={txn.get('txn_id')}")
        return None

    except requests.exceptions.ConnectionError:
        logging.error(f"🔌 {endpoint.upper()} connection error | gateway down?")
        return None

    except Exception as e:
        logging.error(f"❌ {endpoint.upper()} error: {e}")
        return None


# -----------------------------
# Public APIs
# -----------------------------
def send_hold(txn):
    return _send_request("hold", txn)


def send_block(txn):
    return _send_request("block", txn)
