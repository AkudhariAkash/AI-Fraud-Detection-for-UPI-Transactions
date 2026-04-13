from fastapi import APIRouter
import logging

from ..services.db_service import fetch_observability_metrics

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@router.get("/observability/metrics")
def observability_metrics():
    try:
        return fetch_observability_metrics()
    except Exception as exc:
        logging.error(f"Observability metrics error: {exc}")
        return {
            "inference_latency_ms": {"p50": 0, "p95": 0, "p99": 0},
            "fraud_alert_rate": {"per_minute": 0, "per_hour": 0},
            "false_positive_rate": 0,
            "fraud_catch_rate": 0,
            "ensemble_score_distribution": {"mean_shift": 0},
            "gateway_webhook_latency_ms": 0,
            "gateway_webhook_failure_rate": 0,
            "kafka_consumer_lag": 0,
            "genai_rationale_first_token_ms": 0,
            "model_feature_drift_psi": 0,
            "throughput": {"transactions_per_minute": 0},
        }
