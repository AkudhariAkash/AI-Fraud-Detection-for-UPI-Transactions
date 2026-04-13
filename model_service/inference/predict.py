import torch
import numpy as np
import logging

# ✅ FIXED IMPORTS
from inference.load_models import load_all_models
from inference.preprocess import preprocess

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Global Model Cache
# -----------------------------
models_loaded = False
models = {}
warned_messages = set()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")


# -----------------------------
# Initialize Models (LOAD ONCE)
# -----------------------------
def init_models(input_dim):
    global models_loaded, models

    if not models_loaded:
        models = load_all_models(input_dim)
        models_loaded = True
        logging.info("✅ All models initialized")


# -----------------------------
# Normalize helper
# -----------------------------
def normalize(value, min_val=0.0, max_val=1.0):
    if max_val - min_val == 0:
        return 0.0
    return float((value - min_val) / (max_val - min_val))


def warn_once(message):
    if message in warned_messages:
        return
    warned_messages.add(message)
    logging.warning(message)


def expected_features(scaler, model, fallback):
    if scaler is not None and hasattr(scaler, "n_features_in_"):
        return int(scaler.n_features_in_)
    if model is not None and hasattr(model, "n_features_in_"):
        return int(model.n_features_in_)
    return int(fallback)


def adapt_features(X, expected):
    current = X.shape[1]
    if current == expected:
        return X
    if current > expected:
        return X[:, :expected]
    padded = np.zeros((X.shape[0], expected), dtype=X.dtype)
    padded[:, :current] = X
    return padded


# -----------------------------
# Prediction Function
# -----------------------------
def predict(txn):
    try:
        # -------------------------
        # Preprocess
        # -------------------------
        X = preprocess(txn.get("features", {}))

        # -------------------------
        # Load models once
        # -------------------------
        init_models(X.shape[1])

        supervised_model = models.get("supervised")
        iso_model = models.get("isolation_forest")
        ae_model = models.get("autoencoder")

        scalers = models.get("scalers", {})

        sup_scaler = scalers.get("supervised")
        unsup_scaler = scalers.get("unsupervised")
        ae_scaler = scalers.get("autoencoder")

        results = {}

        # -------------------------
        # 1. Supervised Model
        # -------------------------
        try:
            sup_expected = expected_features(sup_scaler, supervised_model, X.shape[1])
            X_sup_raw = adapt_features(X, sup_expected)
            if X.shape[1] != sup_expected:
                warn_once(f"⚠️ Supervised feature width adjusted from {X.shape[1]} to {sup_expected}")
            X_sup = sup_scaler.transform(X_sup_raw) if sup_scaler else X_sup_raw

            if supervised_model is not None:
                prob = supervised_model.predict_proba(X_sup)[0][1]
            else:
                prob = 0.0

        except Exception as e:
            logging.warning(f"⚠️ Supervised error: {e}")
            prob = 0.0

        results["fraud_prob"] = float(prob)

        # -------------------------
        # 2. Isolation Forest
        # -------------------------
        try:
            unsup_expected = expected_features(unsup_scaler, iso_model, X.shape[1])
            X_unsup_raw = adapt_features(X, unsup_expected)
            if X.shape[1] != unsup_expected:
                warn_once(f"⚠️ Isolation feature width adjusted from {X.shape[1]} to {unsup_expected}")
            X_unsup = unsup_scaler.transform(X_unsup_raw) if unsup_scaler else X_unsup_raw

            if iso_model is not None:
                raw_score = -iso_model.decision_function(X_unsup)[0]
                iso_score = normalize(raw_score)
            else:
                iso_score = 0.0

        except Exception as e:
            logging.warning(f"⚠️ Isolation Forest error: {e}")
            iso_score = 0.0

        results["iso_score"] = float(iso_score)

        # -------------------------
        # 3. Autoencoder
        # -------------------------
        try:
            ae_expected = expected_features(ae_scaler, None, X.shape[1])
            X_ae_raw = adapt_features(X, ae_expected)
            if X.shape[1] != ae_expected:
                warn_once(f"⚠️ Autoencoder feature width adjusted from {X.shape[1]} to {ae_expected}")
            X_ae = ae_scaler.transform(X_ae_raw) if ae_scaler else X_ae_raw

            if ae_model is not None:
                X_tensor = torch.tensor(X_ae, dtype=torch.float32).to(device)

                with torch.no_grad():
                    recon = ae_model(X_tensor).cpu().numpy()

                recon_error = float(np.mean((X_ae - recon) ** 2))
                recon_error = normalize(recon_error)
            else:
                recon_error = 0.0

        except Exception as e:
            logging.warning(f"⚠️ Autoencoder error: {e}")
            recon_error = 0.0

        results["recon_error"] = float(recon_error)

        # -------------------------
        # 4. Hybrid Risk Score
        # -------------------------
        final_score = (
            0.5 * results["fraud_prob"] +
            0.3 * results["iso_score"] +
            0.2 * results["recon_error"]
        )

        results["final_score"] = float(final_score)

        # -------------------------
        # 5. Fraud Decision
        # -------------------------
        results["is_fraud"] = int(final_score > 0.5)

        return results

    except Exception as e:
        logging.error(f"❌ Prediction error: {e}")

        return {
            "fraud_prob": 0.0,
            "iso_score": 0.0,
            "recon_error": 0.0,
            "final_score": 0.0,
            "is_fraud": 0
        }
