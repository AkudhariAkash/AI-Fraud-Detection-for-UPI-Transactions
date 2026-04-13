# model-service/shap/shap_explainer.py

import joblib
import logging
import numpy as np
import os

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Paths (FIXED)
# -----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(__file__))

MODEL_PATH = os.path.join(BASE_DIR, "models", "supervised", "xgb.pkl")

# -----------------------------
# Global cache
# -----------------------------
model = None
explainer = None
initialized = False
disabled_reason = None


# -----------------------------
# Initialize SHAP (LOAD ONCE)
# -----------------------------
def init_shap():
    global model, explainer, initialized, disabled_reason

    if initialized:
        return
    if disabled_reason is not None:
        return

    try:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}")

        model = joblib.load(MODEL_PATH)
        # Avoid local package shadowing of external shap dependency.
        import importlib.util
        spec = importlib.util.find_spec("shap")
        if spec is None or spec.origin is None:
            disabled_reason = "shap package not found"
            logging.warning("⚠️ SHAP disabled: shap package not found")
            return
        if "model_service/shap" in spec.origin.replace("\\", "/"):
            disabled_reason = "local shap package shadowing external shap"
            logging.warning("⚠️ SHAP disabled: local package name shadows external shap library")
            return

        import importlib
        shap_lib = importlib.import_module("shap")
        tree_explainer = getattr(shap_lib, "TreeExplainer", None)
        if tree_explainer is None:
            disabled_reason = "TreeExplainer missing in shap package"
            logging.warning("⚠️ SHAP disabled: TreeExplainer unavailable")
            return
        explainer = tree_explainer(model)

        initialized = True
        logging.info("✅ SHAP explainer initialized")

    except Exception as e:
        disabled_reason = str(e)
        logging.warning(f"⚠️ SHAP disabled: {e}")
        model = None
        explainer = None
        initialized = False


# -----------------------------
# Get SHAP values
# -----------------------------
def get_shap_values(X):
    """
    Compute SHAP values safely
    """

    try:
        init_shap()

        if explainer is None:
            return np.zeros((X.shape[0], X.shape[1]))

        shap_values = explainer.shap_values(X)

        # Handle different SHAP outputs
        if isinstance(shap_values, list):
            shap_values = shap_values[0]

        return np.array(shap_values)

    except Exception as e:
        logging.warning(f"⚠️ SHAP fallback used: {e}")
        # Safe fallback
        return np.zeros((X.shape[0], X.shape[1]))


# -----------------------------
# Feature Importance
# -----------------------------
def get_feature_importance(X):
    """
    Mean absolute SHAP values
    """

    try:
        shap_vals = get_shap_values(X)

        importance = np.abs(shap_vals).mean(axis=0)

        return importance

    except Exception as e:
        logging.error(f"❌ Feature importance error: {e}")
        return np.zeros(X.shape[1])


# -----------------------------
# Top Features
# -----------------------------
def get_top_features(X, feature_names, top_n=5):
    """
    Get top N important features
    """

    try:
        shap_vals = get_shap_values(X)

        if shap_vals is None or len(shap_vals) == 0:
            return []

        shap_row = shap_vals[0]

        feature_contributions = list(zip(feature_names, shap_row))

        # Sort by absolute importance
        feature_contributions.sort(
            key=lambda x: abs(x[1]),
            reverse=True
        )

        return feature_contributions[:top_n]

    except Exception as e:
        logging.error(f"❌ Top feature extraction error: {e}")
        return []
