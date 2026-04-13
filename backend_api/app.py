# backend-api/app.py

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import logging
import time
import uuid
from prometheus_client import Gauge, generate_latest, CONTENT_TYPE_LATEST

# ✅ FIXED imports (relative)
from .routes.transactions import router as txn_router
from .routes.alerts import router as alert_router
from .routes.genai import router as genai_router
from .routes.stream import router as stream_router
from .routes.dashboard import router as dashboard_router
from .routes.investigator import router as investigator_router
from .routes.analyst import router as analyst_router
from .routes.performance import router as performance_router
from .routes.graph import router as graph_router
from .routes.observability import router as observability_router
from .services.db_service import fetch_observability_metrics

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# App Init
# -----------------------------
app = FastAPI(
    title="UPI Fraud Detection API",
    version="1.0.0",
    description="Backend API for real-time fraud monitoring"
)

# -----------------------------
# CORS (restrict in prod)
# -----------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OBS_GAUGES = {
    "inference_latency_p50_ms": Gauge("fraud_inference_latency_p50_ms", "Inference latency p50 in ms"),
    "inference_latency_p95_ms": Gauge("fraud_inference_latency_p95_ms", "Inference latency p95 in ms"),
    "inference_latency_p99_ms": Gauge("fraud_inference_latency_p99_ms", "Inference latency p99 in ms"),
    "fraud_alert_rate_per_minute": Gauge("fraud_alert_rate_per_minute", "Fraud alert rate per minute"),
    "fraud_alert_rate_per_hour": Gauge("fraud_alert_rate_per_hour", "Fraud alert rate per hour"),
    "false_positive_rate_percent": Gauge("fraud_false_positive_rate_percent", "False positive rate in percent"),
    "fraud_catch_rate_percent": Gauge("fraud_catch_rate_percent", "Fraud catch rate in percent"),
    "ensemble_score_mean_shift": Gauge("fraud_ensemble_score_mean_shift", "Ensemble score mean shift"),
    "gateway_webhook_latency_ms": Gauge("fraud_gateway_webhook_latency_ms", "Gateway webhook latency in ms"),
    "gateway_webhook_failure_rate_percent": Gauge("fraud_gateway_webhook_failure_rate_percent", "Gateway webhook failure rate in percent"),
    "kafka_consumer_lag": Gauge("fraud_kafka_consumer_lag", "Kafka consumer lag"),
    "genai_first_token_ms": Gauge("fraud_genai_first_token_ms", "GenAI first token latency in ms"),
    "model_feature_drift_psi": Gauge("fraud_model_feature_drift_psi", "Model feature drift PSI"),
    "throughput_txn_per_minute": Gauge("fraud_throughput_txn_per_minute", "Transactions per minute"),
}

# -----------------------------
# Request Logging Middleware
# -----------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    logging.info(f"[{request_id}] ➡️ {request.method} {request.url}")

    response = await call_next(request)

    duration = round(time.time() - start_time, 3)
    logging.info(f"[{request_id}] ⬅️ {response.status_code} ({duration}s)")

    return response


# -----------------------------
# Routers
# -----------------------------
app.include_router(txn_router, prefix="/api/v1", tags=["Transactions"])
app.include_router(alert_router, prefix="/api/v1", tags=["Alerts"])
app.include_router(genai_router, prefix="/api/v1", tags=["GenAI"])
app.include_router(stream_router, prefix="/api/v1", tags=["Streaming"])
app.include_router(dashboard_router, prefix="/api/v1", tags=["Dashboard"])
app.include_router(investigator_router, prefix="/api/v1", tags=["Investigator"])
app.include_router(analyst_router, prefix="/api/v1", tags=["Analyst"])
app.include_router(performance_router, prefix="/api/v1", tags=["Performance"])
app.include_router(graph_router, prefix="/api/v1", tags=["Graph"])
app.include_router(observability_router, prefix="/api/v1", tags=["Observability"])


# -----------------------------
# Health Check
# -----------------------------
@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    payload = fetch_observability_metrics() or {}
    latency = payload.get("inference_latency_ms", {}) or {}
    alert_rate = payload.get("fraud_alert_rate", {}) or {}
    throughput = payload.get("throughput", {}) or {}
    shift = payload.get("ensemble_score_distribution", {}) or {}

    OBS_GAUGES["inference_latency_p50_ms"].set(float(latency.get("p50") or 0))
    OBS_GAUGES["inference_latency_p95_ms"].set(float(latency.get("p95") or 0))
    OBS_GAUGES["inference_latency_p99_ms"].set(float(latency.get("p99") or 0))
    OBS_GAUGES["fraud_alert_rate_per_minute"].set(float(alert_rate.get("per_minute") or 0))
    OBS_GAUGES["fraud_alert_rate_per_hour"].set(float(alert_rate.get("per_hour") or 0))
    OBS_GAUGES["false_positive_rate_percent"].set(float(payload.get("false_positive_rate") or 0))
    OBS_GAUGES["fraud_catch_rate_percent"].set(float(payload.get("fraud_catch_rate") or 0))
    OBS_GAUGES["ensemble_score_mean_shift"].set(float(shift.get("mean_shift") or 0))
    OBS_GAUGES["gateway_webhook_latency_ms"].set(float(payload.get("gateway_webhook_latency_ms") or 0))
    OBS_GAUGES["gateway_webhook_failure_rate_percent"].set(float(payload.get("gateway_webhook_failure_rate") or 0))
    OBS_GAUGES["kafka_consumer_lag"].set(float(payload.get("kafka_consumer_lag") or 0))
    OBS_GAUGES["genai_first_token_ms"].set(float(payload.get("genai_rationale_first_token_ms") or 0))
    OBS_GAUGES["model_feature_drift_psi"].set(float(payload.get("model_feature_drift_psi") or 0))
    OBS_GAUGES["throughput_txn_per_minute"].set(float(throughput.get("transactions_per_minute") or 0))

    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# -----------------------------
# Root
# -----------------------------
@app.get("/")
def root():
    return {
        "message": "🚀 Backend API Running",
        "version": "1.0.0"
    }
