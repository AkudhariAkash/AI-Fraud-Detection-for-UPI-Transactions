# feature-service/merchant.py

from redis_client import redis_client
import logging

# Known trusted merchants
MERCHANTS = ["amazon@ybl", "flipkart@ibl", "swiggy@oksbi"]

# TTL (7 days)
MERCHANT_TTL = 7 * 24 * 60 * 60


def merchant_features(receiver):
    """
    Compute merchant-related fraud features.
    """

    try:
        key = f"merchant:{receiver}"

        # -----------------------------
        # Base classification
        # -----------------------------
        is_merchant = int(receiver in MERCHANTS)

        # -----------------------------
        # Get transaction count
        # -----------------------------
        txn_count = redis_client.get(key)
        txn_count = int(txn_count) if txn_count else 0

        # -----------------------------
        # Risk scoring
        # -----------------------------
        # Known merchants → low risk
        if is_merchant:
            merchant_risk = 0.1
        else:
            # Unknown receivers → higher risk based on activity
            merchant_risk = min(txn_count / 20, 1.0)

        # Suspicious merchant (new + high activity)
        is_suspicious_merchant = int(not is_merchant and txn_count > 10)

        # -----------------------------
        # Update Redis
        # -----------------------------
        pipe = redis_client.pipeline()
        pipe.incr(key)
        pipe.expire(key, MERCHANT_TTL)
        pipe.execute()

        return {
            "is_merchant": is_merchant,
            "merchant_txn_count": txn_count,
            "merchant_risk_score": merchant_risk,
            "is_suspicious_merchant": is_suspicious_merchant
        }

    except Exception as e:
        logging.error(f"❌ Merchant feature error: {e}")

        return {
            "is_merchant": 0,
            "merchant_txn_count": 0,
            "merchant_risk_score": 0.0,
            "is_suspicious_merchant": 0
        }