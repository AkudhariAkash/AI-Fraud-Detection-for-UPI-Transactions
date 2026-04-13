import numpy as np
import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Feature Order (FIXED)
# -----------------------------
FEATURE_ORDER = [
    # Velocity
    "txn_count_60", "txn_count_300", "txn_count_900", "txn_count_3600",
    "amount_sum_1hr", "is_burst_activity", "velocity_acceleration",
    "velocity_risk_score", "is_high_velocity",

    # Amount
    "amount", "amount_zscore", "amount_vs_avg", "amount_vs_max",
    "amount_log", "amount_range_pos",
    "is_high_amount", "is_low_amount", "is_round_amount",

    # Temporal
    "hour", "day_of_week", "is_weekend", "is_night",
    "is_business_hours", "hour_sin", "hour_cos",
    "day_sin", "day_cos", "time_risk_score",

    # Device
    "is_new_device", "device_count", "device_risk_score",

    # Geo
    "is_new_city", "city_count", "geo_risk_score", "is_geo_anomaly",

    # Graph
    "sender_out_degree", "receiver_in_degree",
    "pagerank_sender", "pagerank_receiver",
    "is_hub_sender", "is_sink_receiver", "is_suspicious_cluster",

    # Merchant
    "is_merchant", "merchant_txn_count",
    "merchant_risk_score", "is_suspicious_merchant",

    # VPA
    "vpa_age_days", "is_new_account",
    "is_very_new_account", "vpa_risk_score"
]

# Precompute index map (🔥 performance boost)
FEATURE_INDEX = {k: i for i, k in enumerate(FEATURE_ORDER)}


# -----------------------------
# Safe Value Conversion
# -----------------------------
def safe_float(value):
    if value is None:
        return 0.0

    if isinstance(value, bool):
        return float(int(value))

    try:
        return float(value)
    except:
        return 0.0


# -----------------------------
# Preprocess Function
# -----------------------------
def preprocess(features_dict):
    """
    Convert feature dict → numpy array
    """

    try:
        # -------------------------
        # Initialize vector
        # -------------------------
        vector = np.zeros(len(FEATURE_ORDER), dtype=np.float32)

        missing_count = 0

        # -------------------------
        # Fill values
        # -------------------------
        for key, idx in FEATURE_INDEX.items():
            if key in features_dict:
                vector[idx] = safe_float(features_dict[key])
            else:
                missing_count += 1

        # -------------------------
        # Debug logging
        # -------------------------
        if missing_count > 0:
            logging.debug(f"⚠️ Missing {missing_count} features filled with 0")

        # -------------------------
        # Reshape for model
        # -------------------------
        return vector.reshape(1, -1)

    except Exception as e:
        logging.error(f"❌ Preprocessing error: {e}")

        return np.zeros((1, len(FEATURE_ORDER)), dtype=np.float32)