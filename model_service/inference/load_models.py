import os
import joblib
import torch
import logging

# ✅ FIXED IMPORT (absolute path)
from train.train_autoencoder import Autoencoder

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Base Paths
# -----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "models")

SUPERVISED_MODEL_PATH = os.path.join(MODEL_DIR, "supervised", "xgb.pkl")
ISO_MODEL_PATH = os.path.join(MODEL_DIR, "unsupervised", "isolation_forest.pkl")
AE_MODEL_PATH = os.path.join(MODEL_DIR, "deep_learning", "autoencoder.pt")

# ⚠️ Keep scalers separate (important for consistency)
SUP_SCALER_PATH = os.path.join(MODEL_DIR, "scaler", "standard_scaler.pkl")
UNSUP_SCALER_PATH = os.path.join(MODEL_DIR, "scaler", "unsupervised_scaler.pkl")
AE_SCALER_PATH = os.path.join(MODEL_DIR, "scaler", "autoencoder_scaler.pkl")


# -----------------------------
# Load Models
# -----------------------------
def load_all_models(input_dim):
    """
    Load all trained models for inference
    """

    supervised_model = None
    iso_model = None
    ae_model = None

    scalers = {
        "supervised": None,
        "unsupervised": None,
        "autoencoder": None
    }

    # -----------------------------
    # Supervised Model
    # -----------------------------
    try:
        if os.path.exists(SUPERVISED_MODEL_PATH):
            supervised_model = joblib.load(SUPERVISED_MODEL_PATH)
            logging.info("✅ Supervised model loaded")
        else:
            logging.warning(f"⚠️ Supervised model not found: {SUPERVISED_MODEL_PATH}")
    except Exception as e:
        logging.error(f"❌ Error loading supervised model: {e}")

    # -----------------------------
    # Isolation Forest
    # -----------------------------
    try:
        if os.path.exists(ISO_MODEL_PATH):
            iso_model = joblib.load(ISO_MODEL_PATH)
            logging.info("✅ Isolation Forest loaded")
        else:
            logging.warning(f"⚠️ Isolation Forest not found: {ISO_MODEL_PATH}")
    except Exception as e:
        logging.error(f"❌ Error loading Isolation Forest: {e}")

    # -----------------------------
    # Autoencoder
    # -----------------------------
    try:
        if os.path.exists(AE_MODEL_PATH):
            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

            ae_model = Autoencoder(input_dim)
            ae_model.load_state_dict(torch.load(AE_MODEL_PATH, map_location=device))
            ae_model.to(device)
            ae_model.eval()

            logging.info("✅ Autoencoder loaded")
        else:
            logging.warning(f"⚠️ Autoencoder not found: {AE_MODEL_PATH}")
    except Exception as e:
        logging.error(f"❌ Error loading Autoencoder: {e}")

    # -----------------------------
    # Load Scalers (IMPORTANT FIX)
    # -----------------------------
    try:
        if os.path.exists(SUP_SCALER_PATH):
            scalers["supervised"] = joblib.load(SUP_SCALER_PATH)
            logging.info("✅ Supervised scaler loaded")
    except Exception as e:
        logging.error(f"❌ Supervised scaler error: {e}")

    try:
        if os.path.exists(UNSUP_SCALER_PATH):
            scalers["unsupervised"] = joblib.load(UNSUP_SCALER_PATH)
            logging.info("✅ Unsupervised scaler loaded")
    except Exception as e:
        logging.error(f"❌ Unsupervised scaler error: {e}")

    try:
        if os.path.exists(AE_SCALER_PATH):
            scalers["autoencoder"] = joblib.load(AE_SCALER_PATH)
            logging.info("✅ Autoencoder scaler loaded")
    except Exception as e:
        logging.error(f"❌ Autoencoder scaler error: {e}")

    # -----------------------------
    # Return All
    # -----------------------------
    return {
        "supervised": supervised_model,
        "isolation_forest": iso_model,
        "autoencoder": ae_model,
        "scalers": scalers
    }
