# ensemble-service/thresholds.py

import os
import logging

# -----------------------------
# Default Thresholds
# -----------------------------
DEFAULT_THRESHOLDS = {
    "legitimate": 0.30,
    "suspicious": 0.55,
    "high_risk": 0.80
}

# -----------------------------
# Default Weights
# -----------------------------
DEFAULT_WEIGHTS = {
    "supervised": 0.5,
    "isolation": 0.25,
    "autoencoder": 0.25
}


# -----------------------------
# Load Thresholds (with override)
# -----------------------------
def load_thresholds():
    try:
        thresholds = {
            "legitimate": float(os.getenv("TH_LEGIT", DEFAULT_THRESHOLDS["legitimate"])),
            "suspicious": float(os.getenv("TH_SUSPICIOUS", DEFAULT_THRESHOLDS["suspicious"])),
            "high_risk": float(os.getenv("TH_HIGH_RISK", DEFAULT_THRESHOLDS["high_risk"]))
        }

        # Validate order
        if not (thresholds["legitimate"] < thresholds["suspicious"] < thresholds["high_risk"]):
            logging.warning("⚠️ Invalid threshold order, using defaults")
            return DEFAULT_THRESHOLDS

        return thresholds

    except Exception as e:
        logging.error(f"❌ Threshold loading error: {e}")
        return DEFAULT_THRESHOLDS


# -----------------------------
# Load Weights (with override)
# -----------------------------
def load_weights():
    try:
        weights = {
            "supervised": float(os.getenv("W_SUPERVISED", DEFAULT_WEIGHTS["supervised"])),
            "isolation": float(os.getenv("W_ISOLATION", DEFAULT_WEIGHTS["isolation"])),
            "autoencoder": float(os.getenv("W_AUTOENCODER", DEFAULT_WEIGHTS["autoencoder"]))
        }

        total = sum(weights.values())

        # Normalize weights if not 1
        if total == 0:
            logging.warning("⚠️ Weight sum is 0, using defaults")
            return DEFAULT_WEIGHTS

        weights = {k: v / total for k, v in weights.items()}

        return weights

    except Exception as e:
        logging.error(f"❌ Weight loading error: {e}")
        return DEFAULT_WEIGHTS


# -----------------------------
# Final Config (used everywhere)
# -----------------------------
THRESHOLDS = load_thresholds()
WEIGHTS = load_weights()