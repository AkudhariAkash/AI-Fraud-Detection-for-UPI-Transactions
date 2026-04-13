# feature-service/vpa.py

import time
from redis_client import redis_client
import logging

# Optional TTL (30 days)
VPA_TTL = 30 * 24 * 60 * 60


def vpa_features(vpa):
    """
    Compute VPA/account-based fraud features.
    """

    try:
        key = f"vpa:first_seen:{vpa}"

        now = time.time()

        # -----------------------------
        # Initialize if first time
        # -----------------------------
        if not redis_client.exists(key):
            redis_client.set(key, now)
            redis_client.expire(key, VPA_TTL)

        # -----------------------------
        # Calculate age
        # -----------------------------
        first_seen = float(redis_client.get(key))
        age_seconds = now - first_seen
        age_days = age_seconds / 86400

        # -----------------------------
        # Risk Features
        # -----------------------------
        is_new_account = int(age_days < 1)       # less than 1 day
        is_very_new = int(age_days < 0.1)        # less than ~2.4 hours

        # Risk score (new accounts → higher risk)
        if age_days < 1:
            risk = 1.0
        elif age_days < 7:
            risk = 0.7
        elif age_days < 30:
            risk = 0.3
        else:
            risk = 0.1

        return {
            "vpa_age_days": age_days,
            "is_new_account": is_new_account,
            "is_very_new_account": is_very_new,
            "vpa_risk_score": risk
        }

    except Exception as e:
        logging.error(f"❌ VPA feature error: {e}")

        return {
            "vpa_age_days": 0,
            "is_new_account": 0,
            "is_very_new_account": 0,
            "vpa_risk_score": 0.0
        }