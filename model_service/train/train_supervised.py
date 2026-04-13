# model-service/train/train_supervised.py

import joblib
import logging
import os
import json
import pandas as pd
import psycopg2

from xgboost import XGBClassifier
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    recall_score,
    precision_score,
    accuracy_score,
    f1_score,
    fbeta_score,
    roc_auc_score,
    average_precision_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from .smote_pipeline import apply_smote
from .model_selector import select_best_model, DEFAULT_WEIGHTS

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
SUP_DIR = os.path.join(MODEL_DIR, "supervised")
SCALER_DIR = os.path.join(MODEL_DIR, "scaler")
METRICS_FILE = os.path.join(SUP_DIR, "model_metrics.json")

os.makedirs(SUP_DIR, exist_ok=True)
os.makedirs(SCALER_DIR, exist_ok=True)

# -----------------------------
# Load Data (FIXED)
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

        # Target
        y = df["label"].values

        # Drop non-feature columns
        X = df.drop(columns=["label", "txn_id"], errors="ignore")

        logging.info(f"✅ Loaded {len(X)} rows with {X.shape[1]} features")

        return X.values, y

    except Exception as e:
        logging.error(f"❌ Data load error: {e}")
        return None, None

# -----------------------------
# Train Models
# -----------------------------
def train_models(X, y):
    try:
        logging.info("🚀 Starting training...")

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, stratify=y, random_state=42
        )

        # SMOTE
        X_train, y_train = apply_smote(X_train, y_train)

        # Scaling
        scaler = StandardScaler()
        X_train = scaler.fit_transform(X_train)
        X_test = scaler.transform(X_test)

        joblib.dump(scaler, os.path.join(SCALER_DIR, "standard_scaler.pkl"))
        logging.info("✅ Scaler saved")

        models = {
            "xgb": XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                eval_metric="logloss"
            ),
            "lgbm": LGBMClassifier(),
            "catboost": CatBoostClassifier(verbose=0),
            "rf": RandomForestClassifier(n_estimators=100)
        }

        results = {}
        leaderboard = []

        for name, model in models.items():
            logging.info(f"🔹 Training {name}")

            model.fit(X_train, y_train)

            preds = model.predict(X_test)
            probs = model.predict_proba(X_test)[:, 1]

            precision = precision_score(y_test, preds, zero_division=0)
            recall = recall_score(y_test, preds)
            accuracy = accuracy_score(y_test, preds)
            f1 = f1_score(y_test, preds, zero_division=0)
            f2 = fbeta_score(y_test, preds, beta=2)
            auc = roc_auc_score(y_test, probs)
            pr_auc = average_precision_score(y_test, probs)

            logging.info(
                f"{name} → Precision:{precision:.4f} Recall:{recall:.4f} "
                f"F1:{f1:.4f} F2:{f2:.4f} AUC:{auc:.4f} PR-AUC:{pr_auc:.4f}"
            )

            results[name] = {
                "model": model,
                "precision": precision,
                "recall": recall,
                "accuracy": accuracy,
                "f1": f1,
                "f2": f2,
                "auc": auc,
                "pr_auc": pr_auc,
            }

            leaderboard.append(
                {
                    "model_name": name,
                    "precision": float(precision),
                    "recall": float(recall),
                    "accuracy": float(accuracy),
                    "f1": float(f1),
                    "f2": float(f2),
                    "auc": float(auc),
                    "pr_auc": float(pr_auc),
                    "selection_score": float(
                        (DEFAULT_WEIGHTS["recall"] * recall)
                        + (DEFAULT_WEIGHTS["f2"] * f2)
                        + (DEFAULT_WEIGHTS["auc"] * auc)
                    ),
                }
            )

            # Save each model
            joblib.dump(model, os.path.join(SUP_DIR, f"{name}.pkl"))

        # Select best model
        best_name, best_model, best_score = select_best_model(results)

        logging.info(f"🏆 Best model: {best_name}")

        leaderboard.sort(key=lambda item: item["selection_score"], reverse=True)
        top = leaderboard[0] if leaderboard else None
        second = leaderboard[1] if len(leaderboard) > 1 else None
        margin = (
            float(top["selection_score"] - second["selection_score"])
            if top and second
            else float(top["selection_score"]) if top else 0.0
        )

        selection_summary = {
            "selected_model": best_name,
            "selection_score": float(best_score),
            "weights": {
                "recall": DEFAULT_WEIGHTS["recall"],
                "f2": DEFAULT_WEIGHTS["f2"],
                "auc": DEFAULT_WEIGHTS["auc"],
            },
            "reason": (
                f"Selected '{best_name}' because it achieved the highest weighted "
                f"score using recall({DEFAULT_WEIGHTS['recall']}), "
                f"f2({DEFAULT_WEIGHTS['f2']}), auc({DEFAULT_WEIGHTS['auc']}). "
                f"Winning margin: {margin:.4f}."
            ),
        }

        payload = {
            "leaderboard": leaderboard,
            "selection": selection_summary,
        }
        with open(METRICS_FILE, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, indent=2)
        logging.info(f"✅ Model metrics written to {METRICS_FILE}")

        # Save XGB for SHAP
        joblib.dump(results["xgb"]["model"], os.path.join(SUP_DIR, "xgb.pkl"))

        logging.info("✅ All models saved")

    except Exception as e:
        logging.error(f"❌ Training error: {e}")

# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    X, y = load_data()

    if X is not None and y is not None:
        train_models(X, y)
    else:
        logging.error("❌ Training stopped (no data)")
