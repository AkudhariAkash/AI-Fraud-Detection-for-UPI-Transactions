# feature-service/velocity.py

import time
from redis_client import redis_client
import logging

# -----------------------------
# Time Windows (seconds)
# -----------------------------
WINDOWS = [60, 300, 900, 3600]  # 1min, 5min, 15min, 1hr


# -----------------------------
# Update Velocity Data
# -----------------------------
def update_velocity(sender, amount):
    """
    Update transaction velocity and amount stats in Redis.
    """

    try:
        now = time.time()
        pipe = redis_client.pipeline()

        for w in WINDOWS:
            key = f"vel:{sender}:{w}"

            # Add timestamp
            pipe.zadd(key, {str(now): now})

            # Remove old entries
            pipe.zremrangebyscore(key, 0, now - w)

            # Set TTL
            pipe.expire(key, w)

        # Amount tracking (1 hour window)
        amt_key = f"amt:{sender}:1hr"
        pipe.incrbyfloat(amt_key, amount)
        pipe.expire(amt_key, 3600)

        pipe.execute()

    except Exception as e:
        logging.error(f"❌ Velocity update error: {e}")


# -----------------------------
# Get Velocity Features
# -----------------------------
def get_velocity_features(sender):
    """
    Compute velocity-based fraud features.
    """

    try:
        now = time.time()
        features = {}

        pipe = redis_client.pipeline()

        # Fetch counts
        for w in WINDOWS:
            key = f"vel:{sender}:{w}"
            pipe.zcount(key, now - w, now)

        # Fetch amount
        pipe.get(f"amt:{sender}:1hr")

        results = pipe.execute()

        # -----------------------------
        # Parse Results
        # -----------------------------
        counts = results[:len(WINDOWS)]
        amount_sum = float(results[-1] or 0)

        # Add counts
        for i, w in enumerate(WINDOWS):
            features[f"txn_count_{w}"] = counts[i]

        features["amount_sum_1hr"] = amount_sum

        # -----------------------------
        # Derived Features
        # -----------------------------
        txn_1m = features.get("txn_count_60", 0)
        txn_5m = features.get("txn_count_300", 0)
        txn_15m = features.get("txn_count_900", 0)

        # Burst detection
        is_burst = int(txn_1m > 10)

        # Acceleration (increase in rate)
        velocity_acceleration = txn_1m - (txn_5m / 5)

        # Risk score (normalized)
        velocity_risk_score = min(txn_1m / 20 + txn_5m / 50, 1.0)

        # High velocity flag
        is_high_velocity = int(txn_5m > 20 or txn_1m > 10)

        features.update({
            "is_burst_activity": is_burst,
            "velocity_acceleration": velocity_acceleration,
            "velocity_risk_score": velocity_risk_score,
            "is_high_velocity": is_high_velocity
        })

        return features

    except Exception as e:
        logging.error(f"❌ Velocity feature error: {e}")

        return {
            "txn_count_60": 0,
            "txn_count_300": 0,
            "txn_count_900": 0,
            "txn_count_3600": 0,
            "amount_sum_1hr": 0.0,
            "is_burst_activity": 0,
            "velocity_acceleration": 0.0,
            "velocity_risk_score": 0.0,
            "is_high_velocity": 0
        }