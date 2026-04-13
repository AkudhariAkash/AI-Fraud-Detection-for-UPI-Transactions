from fastapi import APIRouter, Query
import logging

from ..services.db_service import fetch_performance_summary

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@router.get("/performance/summary")
def performance_summary(threshold: float = Query(default=0.7, ge=0.0, le=1.0)):
    try:
        return fetch_performance_summary(threshold=threshold)
    except Exception as exc:
        logging.error(f"Performance summary error: {exc}")
        return {
            "threshold": threshold,
            "confusion_matrix": {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "precision": 0, "recall": 0, "false_positive_rate": 0},
            "model_catch_rate": {"isolation_forest": 0, "autoencoder": 0, "xgboost": 0},
            "model_performance": {
                "isolation_forest": {"model": "Isolation Forest", "threshold": 0.5, "tp": 0, "fp": 0, "tn": 0, "fn": 0, "precision": 0, "recall": 0, "false_positive_rate": 0},
                "autoencoder": {"model": "Autoencoder", "threshold": 0.5, "tp": 0, "fp": 0, "tn": 0, "fn": 0, "precision": 0, "recall": 0, "false_positive_rate": 0},
                "xgboost": {"model": "XGBoost", "threshold": 0.5, "tp": 0, "fp": 0, "tn": 0, "fn": 0, "precision": 0, "recall": 0, "false_positive_rate": 0},
            },
            "drift": {"catch_rate_1h": 0, "baseline_7d": 0, "drift_percent": 0},
            "shap_summary": [],
            "model_leaderboard": [],
            "model_selection": {
                "selected_model": None,
                "selection_score": 0,
                "weights": {"recall": 0.5, "f2": 0.3, "auc": 0.2},
                "reason": "Performance summary unavailable.",
            },
            "data_health": {
                "total_transactions": 0,
                "fraud_labeled_transactions": 0,
                "has_live_data": False,
            },
        }
