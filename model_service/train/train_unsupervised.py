import joblib
import logging
import os
import numpy as np
import pandas as pd
import psycopg2

from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

# ✅ FIXED IMPORT (absolute import)
from model_service.inference.preprocess import FEATURE_ORDER


# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# PostgreSQL Config
# -----------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "dbname": os.getenv("DB_NAME", "upi_fraud"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": int(os.getenv("DB_PORT", "5432"))
}

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(__file__))

MODEL_DIR = os.path.join(BASE_DIR, "models")
UNSUP_DIR = os.path.join(MODEL_DIR, "unsupervised")
SCALER_DIR = os.path.join(MODEL_DIR, "scaler")

os.makedirs(UNSUP_DIR, exist_ok=True)
os.makedirs(SCALER_DIR, exist_ok=True)


# -----------------------------
# Load Data
# -----------------------------
def load_data():
    try:
        logging.info("📥 Loading data from PostgreSQL...")

        conn = psycopg2.connect(**DB_CONFIG)

        query = """
        SELECT 
            t.fraud_label AS label,
            f.*
        FROM public.transactions t
        JOIN public.features f
        ON t.txn_id = f.txn_id
        """

        df = pd.read_sql(query, conn)
        conn.close()

        if df.empty:
            raise ValueError("No data found")

        # Features
        features_df = df.drop(columns=["label"], errors="ignore")

        # Ensure correct feature order
        X = features_df.reindex(columns=FEATURE_ORDER, fill_value=0).values
        y = df["label"].values if "label" in df.columns else None

        logging.info(f"✅ Loaded {len(X)} rows with {X.shape[1]} features")

        return X, y

    except Exception as e:
        logging.error(f"❌ Data load error: {e}")
        return None, None


# -----------------------------
# Normalize Scores
# -----------------------------
def normalize_scores(scores):
    try:
        min_val = np.min(scores)
        max_val = np.max(scores)

        if max_val - min_val == 0:
            return np.zeros_like(scores)

        return (scores - min_val) / (max_val - min_val)

    except Exception as e:
        logging.error(f"❌ Score normalization error: {e}")
        return scores


# -----------------------------
# Train Isolation Forest
# -----------------------------
def train_isolation_forest(X, y=None):
    try:
        logging.info("🚀 Training Isolation Forest...")

        # -------------------------
        # Split Data
        # -------------------------
        if y is not None and len(set(y)) > 1:
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, stratify=y, random_state=42
            )
        else:
            logging.warning("⚠️ Only one class or no labels → using full data")
            X_train = X
            X_test = X
            y_test = None

        # -------------------------
        # Scaling
        # -------------------------
        scaler = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test = scaler.transform(X_test)

        scaler_path = os.path.join(SCALER_DIR, "unsupervised_scaler.pkl")
        joblib.dump(scaler, scaler_path)
        logging.info(f"✅ Scaler saved at {scaler_path}")

        # -------------------------
        # Model
        # -------------------------
        model = IsolationForest(
            n_estimators=200,
            contamination=0.15,   # adjust based on fraud %
            random_state=42,
            n_jobs=-1
        )

        model.fit(X_train)

        # -------------------------
        # Evaluation
        # -------------------------
        if y_test is not None:
            raw_scores = -model.decision_function(X_test)
            scores = normalize_scores(raw_scores)

            try:
                auc = roc_auc_score(y_test, scores)
                logging.info(f"📊 Isolation Forest AUC: {auc:.4f}")
            except Exception as e:
                logging.warning(f"⚠️ AUC calculation failed: {e}")

        # -------------------------
        # Save Model
        # -------------------------
        model_path = os.path.join(UNSUP_DIR, "isolation_forest.pkl")
        joblib.dump(model, model_path)

        logging.info(f"✅ Model saved at {model_path}")

    except Exception as e:
        logging.error(f"❌ Training error: {e}")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    X, y = load_data()

    if X is not None:
        train_isolation_forest(X, y)
    else:
        logging.error("❌ Training stopped (no data)")
