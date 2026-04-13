# model-service/shap/shap_utils.py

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
# Extract SHAP Row Safely
# -----------------------------
def _get_shap_row(shap_values):
    """
    Handle different SHAP output formats safely
    """

    if shap_values is None:
        return None

    try:
        # -------------------------
        # Case 1: list (multiclass)
        # -------------------------
        if isinstance(shap_values, list):
            # Prefer positive class (index 1), fallback to first
            if len(shap_values) > 1:
                shap_values = shap_values[1]
            else:
                shap_values = shap_values[0]

        shap_values = np.array(shap_values)

        # -------------------------
        # Case 2: 2D → take first row
        # -------------------------
        if shap_values.ndim == 2:
            return shap_values[0]

        # -------------------------
        # Case 3: 1D
        # -------------------------
        if shap_values.ndim == 1:
            return shap_values

        return None

    except Exception as e:
        logging.error(f"❌ SHAP row extraction error: {e}")
        return None


# -----------------------------
# Top Feature Extraction
# -----------------------------
def top_features(shap_values, feature_names, top_n=5, normalize=False):
    """
    Get top contributing features based on SHAP values
    """

    try:
        shap_row = _get_shap_row(shap_values)

        if shap_row is None or len(shap_row) == 0:
            return []

        # -------------------------
        # Align feature names safely
        # -------------------------
        if len(feature_names) != len(shap_row):
            logging.warning(
                f"⚠️ Feature mismatch: names={len(feature_names)}, values={len(shap_row)}"
            )

        size = min(len(feature_names), len(shap_row))

        importance = []

        for i in range(size):
            val = shap_row[i]

            # Handle NaN / inf
            if val is None or np.isnan(val) or np.isinf(val):
                val = 0.0

            val = float(val)

            importance.append({
                "feature": feature_names[i],
                "shap_value": val,
                "importance": abs(val)
            })

        # -------------------------
        # Sort by importance
        # -------------------------
        importance.sort(key=lambda x: x["importance"], reverse=True)

        top_feats = importance[:top_n]

        # -------------------------
        # Normalize (optional)
        # -------------------------
        if normalize:
            total = sum(f["importance"] for f in top_feats)

            if total > 0:
                for f in top_feats:
                    f["normalized_importance"] = f["importance"] / total
            else:
                for f in top_feats:
                    f["normalized_importance"] = 0.0

        return top_feats

    except Exception as e:
        logging.error(f"❌ SHAP utils error: {e}")
        return []


# -----------------------------
# Convert to simple list
# -----------------------------
def to_simple_list(feature_list):
    """
    Convert feature dict → simple (name, value)
    """

    try:
        return [
            (f.get("feature"), f.get("shap_value", 0.0))
            for f in feature_list
        ]

    except Exception as e:
        logging.error(f"❌ Conversion error: {e}")
        return []