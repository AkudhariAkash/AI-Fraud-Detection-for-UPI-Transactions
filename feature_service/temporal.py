# feature-service/temporal.py

from datetime import datetime
import math
import logging


def temporal_features(timestamp):
    """
    Generate time-based features for fraud detection.
    """

    try:
        # Handle invalid timestamp
        if not timestamp:
            return {}

        dt = datetime.fromtimestamp(timestamp)

        hour = dt.hour
        day = dt.weekday()

        # -----------------------------
        # Basic Features
        # -----------------------------
        is_weekend = int(day >= 5)
        is_night = int(hour < 6 or hour > 22)
        is_business_hours = int(9 <= hour <= 18)

        # -----------------------------
        # Cyclical Encoding (important for ML)
        # -----------------------------
        hour_sin = math.sin(2 * math.pi * hour / 24)
        hour_cos = math.cos(2 * math.pi * hour / 24)

        day_sin = math.sin(2 * math.pi * day / 7)
        day_cos = math.cos(2 * math.pi * day / 7)

        # -----------------------------
        # Risk Heuristics
        # -----------------------------
        time_risk_score = 0

        if is_night:
            time_risk_score += 0.5

        if is_weekend:
            time_risk_score += 0.2

        if not is_business_hours:
            time_risk_score += 0.3

        time_risk_score = min(time_risk_score, 1.0)

        return {
            "hour": hour,
            "day_of_week": day,
            "is_weekend": is_weekend,
            "is_night": is_night,
            "is_business_hours": is_business_hours,
            "hour_sin": hour_sin,
            "hour_cos": hour_cos,
            "day_sin": day_sin,
            "day_cos": day_cos,
            "time_risk_score": time_risk_score
        }

    except Exception as e:
        logging.error(f"❌ Temporal feature error: {e}")

        return {
            "hour": 0,
            "day_of_week": 0,
            "is_weekend": 0,
            "is_night": 0,
            "is_business_hours": 0,
            "hour_sin": 0.0,
            "hour_cos": 0.0,
            "day_sin": 0.0,
            "day_cos": 0.0,
            "time_risk_score": 0.0
        }