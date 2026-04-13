# backend-api/services/cache.py

from collections import deque
from threading import Lock
import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Cache Config
# -----------------------------
MAX_SIZE = 200

# -----------------------------
# Internal Storage
# -----------------------------
_transactions = deque(maxlen=MAX_SIZE)
_alerts = deque(maxlen=MAX_SIZE)

# Thread safety
txn_lock = Lock()
alert_lock = Lock()


# -----------------------------
# Transaction Cache
# -----------------------------
def add_transaction(txn):
    try:
        with txn_lock:
            _transactions.appendleft(txn)
    except Exception as e:
        logging.error(f"❌ Add txn error: {e}")


def get_transactions():
    with txn_lock:
        return list(_transactions)


def clear_transactions():
    with txn_lock:
        _transactions.clear()


# -----------------------------
# Alert Cache
# -----------------------------
def add_alert(alert):
    try:
        with alert_lock:
            _alerts.appendleft(alert)
    except Exception as e:
        logging.error(f"❌ Add alert error: {e}")


def get_alerts():
    with alert_lock:
        return list(_alerts)


def clear_alerts():
    with alert_lock:
        _alerts.clear()


# -----------------------------
# Stats (Optional)
# -----------------------------
def cache_stats():
    return {
        "transactions": len(_transactions),
        "alerts": len(_alerts),
        "max_size": MAX_SIZE
    }