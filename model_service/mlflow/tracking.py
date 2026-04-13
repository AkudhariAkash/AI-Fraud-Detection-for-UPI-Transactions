import mlflow
import mlflow.sklearn
import mlflow.xgboost
import mlflow.pytorch
import logging
import os
from datetime import datetime

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config
# -----------------------------
MLFLOW_URI = os.getenv("MLFLOW_URI", "http://localhost:5000")
EXPERIMENT_NAME = os.getenv("MLFLOW_EXPERIMENT", "upi_fraud")

# -----------------------------
# Initialize MLflow
# -----------------------------
def init_mlflow():
    try:
        mlflow.set_tracking_uri(MLFLOW_URI)
        mlflow.set_experiment(EXPERIMENT_NAME)

        logging.info(f"✅ MLflow initialized at {MLFLOW_URI}")
        return True

    except Exception as e:
        logging.warning(f"⚠️ MLflow init failed: {e}")
        return False


MLFLOW_ENABLED = init_mlflow()


# -----------------------------
# Detect Model Type
# -----------------------------
def log_model_by_type(model):
    """
    Automatically detect and log model type
    """
    try:
        # sklearn models
        if hasattr(model, "predict") and hasattr(model, "fit"):
            mlflow.sklearn.log_model(model, artifact_path="model")
            return "sklearn"

        # XGBoost booster
        try:
            import xgboost as xgb
            if isinstance(model, xgb.Booster) or "xgboost" in str(type(model)).lower():
                mlflow.xgboost.log_model(model, artifact_path="model")
                return "xgboost"
        except:
            pass

        # PyTorch
        try:
            import torch.nn as nn
            if isinstance(model, nn.Module):
                mlflow.pytorch.log_model(model, artifact_path="model")
                return "pytorch"
        except:
            pass

        logging.warning("⚠️ Unsupported model type for MLflow logging")
        return "unknown"

    except Exception as e:
        logging.warning(f"⚠️ Model logging failed: {e}")
        return "error"


# -----------------------------
# Log Model + Metrics + Params
# -----------------------------
def log_model(model, model_name, metrics=None, params=None, artifacts=None):
    """
    Log model, metrics, params, and artifacts to MLflow
    """

    if not MLFLOW_ENABLED:
        logging.warning("⚠️ MLflow not available, skipping logging")
        return

    try:
        run_name = f"{model_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        active_run = mlflow.active_run()
        nested = bool(active_run)

        if nested:
            logging.info("🔁 Using nested MLflow run")

        with mlflow.start_run(run_name=run_name, nested=nested):

            # -------------------------
            # Log Metrics
            # -------------------------
            if metrics:
                for k, v in metrics.items():
                    try:
                        mlflow.log_metric(k, float(v))
                    except:
                        logging.warning(f"⚠️ Invalid metric {k}: {v}")

            # -------------------------
            # Log Params
            # -------------------------
            if params:
                for k, v in params.items():
                    try:
                        mlflow.log_param(k, v)
                    except:
                        logging.warning(f"⚠️ Invalid param {k}: {v}")

            # -------------------------
            # Log Model
            # -------------------------
            model_type = None
            if model is not None:
                model_type = log_model_by_type(model)

            # -------------------------
            # Log Artifacts
            # -------------------------
            if artifacts:
                for path in artifacts:
                    try:
                        if os.path.exists(path):
                            mlflow.log_artifact(path)
                    except Exception as e:
                        logging.warning(f"⚠️ Artifact log failed: {e}")

            # -------------------------
            # Tags
            # -------------------------
            mlflow.set_tags({
                "model_name": model_name,
                "model_type": model_type,
                "project": "upi_fraud_detection",
                "stage": "training",
                "timestamp": datetime.now().isoformat()
            })

            logging.info(f"✅ Model '{model_name}' logged to MLflow")

    except Exception as e:
        logging.error(f"❌ MLflow logging error: {e}")