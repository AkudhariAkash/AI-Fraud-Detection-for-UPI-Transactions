# ensemble-service/risk_tier.py

import logging

# -----------------------------
# Default Thresholds (fallback)
# -----------------------------
DEFAULT_THRESHOLDS = {
    "legitimate": 0.3,
    "suspicious": 0.6,
    "high_risk": 0.8
}

# Try importing custom thresholds
try:
    from thresholds import THRESHOLDS
except Exception:
    logging.warning("⚠️ Using default risk thresholds")
    THRESHOLDS = DEFAULT_THRESHOLDS


# -----------------------------
# Risk Tier Function
# -----------------------------
def get_risk_tier(score):
    """
    Assign risk tier based on final ensemble score
    """

    try:
        # -------------------------
        # Validate score
        # -------------------------
        if score is None:
            return "UNKNOWN"

        score = float(score)

        # Clip score to [0,1]
        score = max(0.0, min(1.0, score))

        # -------------------------
        # Get thresholds safely
        # -------------------------
        legit_th = THRESHOLDS.get("legitimate", 0.3)
        susp_th = THRESHOLDS.get("suspicious", 0.6)
        high_th = THRESHOLDS.get("high_risk", 0.8)

        # Ensure order (safety)
        if not (legit_th < susp_th < high_th):
            logging.warning("⚠️ Invalid thresholds order, using defaults")
            legit_th, susp_th, high_th = 0.3, 0.6, 0.8

        # -------------------------
        # Tier Classification
        # -------------------------
        if score < legit_th:
            return "Legitimate"

        elif score < susp_th:
            return "Suspicious"

        elif score < high_th:
            return "High-Risk"

        else:
            return "Block"

    except Exception as e:
        logging.error(f"❌ Risk tier error: {e}")
        return "Unknown"
