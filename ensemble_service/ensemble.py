# ensemble-service/ensemble.py

import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Default Weights
# -----------------------------
DEFAULT_WEIGHTS = {
    "supervised": 0.5,
    "isolation": 0.3,
    "autoencoder": 0.2
}

# -----------------------------
# Load Custom Weights
# -----------------------------
def load_weights():
    try:
        from thresholds import WEIGHTS   # ✅ FIXED
        logging.info("✅ Custom ensemble weights loaded")
        return WEIGHTS
    except Exception:
        logging.warning("⚠️ Using default ensemble weights")
        return DEFAULT_WEIGHTS


WEIGHTS = load_weights()


# -----------------------------
# Normalize Function
# -----------------------------
def normalize(value, min_val=0.0, max_val=1.0):
    try:
        if value is None:
            return 0.0

        value = float(value)

        if max_val - min_val == 0:
            return 0.0

        norm = (value - min_val) / (max_val - min_val)
        return max(0.0, min(1.0, norm))

    except Exception as e:
        logging.error(f"❌ Normalize error: {e}")
        return 0.0


# -----------------------------
# Validate Weights
# -----------------------------
def validate_weights(weights):
    try:
        total = sum(weights.values())
        if total == 0:
            return DEFAULT_WEIGHTS

        return {k: v / total for k, v in weights.items()}

    except Exception as e:
        logging.error(f"❌ Weight validation error: {e}")
        return DEFAULT_WEIGHTS


WEIGHTS = validate_weights(WEIGHTS)


# -----------------------------
# Ensemble Score
# -----------------------------
def compute_ensemble_score(predictions):
    try:
        if not isinstance(predictions, dict):
            return 0.0

        fraud_prob = normalize(predictions.get("fraud_prob", 0.0))
        iso_score = normalize(predictions.get("iso_score", 0.0))
        recon_error = normalize(predictions.get("recon_error", 0.0))

        score = (
            WEIGHTS.get("supervised", 0.5) * fraud_prob +
            WEIGHTS.get("isolation", 0.3) * iso_score +
            WEIGHTS.get("autoencoder", 0.2) * recon_error
        )

        return round(max(0.0, min(1.0, score)), 4)

    except Exception as e:
        logging.error(f"❌ Ensemble scoring error: {e}")
        return 0.0