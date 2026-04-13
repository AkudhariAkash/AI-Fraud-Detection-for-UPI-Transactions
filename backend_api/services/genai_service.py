# backend-api/services/genai_service.py

import requests
import logging
import time
import os
from typing import Dict, Any

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config
# -----------------------------
GENAI_BASE_URL = os.getenv("GENAI_URL", "http://127.0.0.1:8002").rstrip("/")
CONNECT_TIMEOUT = 5
READ_TIMEOUT = 60
MAX_RETRIES = 2


def _build_genai_candidates():
    is_docker = os.path.exists("/.dockerenv")
    preferred = [f"{GENAI_BASE_URL}/explain"]
    docker_first = ["http://genai-service:8000/explain"]
    local_first = [
        "http://127.0.0.1:8002/explain",
        "http://localhost:8002/explain",
        "http://127.0.0.1:8000/explain",
        "http://localhost:8000/explain",
    ]

    ordered = preferred + (docker_first + local_first if is_docker else local_first + docker_first)
    deduped = []
    for item in ordered:
        if item not in deduped:
            deduped.append(item)
    return deduped


# -----------------------------
# Stream Generator Wrapper
# -----------------------------
def stream_wrapper(response):
    try:
        for chunk in response.iter_content(chunk_size=50):
            if chunk:
                yield chunk.decode("utf-8")
    except Exception as e:
        logging.error(f"❌ Stream error: {e}")
        yield "\n[Stream interrupted]\n"


def _pick(payload: Dict[str, Any], *keys: str, default=None):
    for key in keys:
        value = payload.get(key)
        if value is not None and value != "":
            return value
    return default


def _local_explanation(txn: Dict[str, Any]) -> str:
    sender = _pick(txn, "sender", "sender_vpa", default="unknown@upi")
    receiver = _pick(txn, "receiver", "receiver_vpa", default="unknown@upi")
    amount = float(_pick(txn, "amount", default=0) or 0)
    risk_tier = str(_pick(txn, "risk_tier", default="unknown")).replace("_", " ").title()
    score = float(_pick(txn, "ensemble_score", "score", default=0) or 0)
    preds = txn.get("predictions", {}) if isinstance(txn.get("predictions"), dict) else {}
    fraud_prob = float(_pick(preds, "fraud_prob", default=score) or 0)
    iso_score = float(_pick(preds, "iso_score", default=0) or 0)
    recon_error = float(_pick(preds, "recon_error", default=0) or 0)

    action = "Allow with monitoring"
    if score >= 0.85 or "Block" in risk_tier:
        action = "Block transaction and escalate to fraud ops immediately"
    elif score >= 0.65 or "High Risk" in risk_tier:
        action = "Place transaction on hold and trigger analyst review"
    elif score >= 0.45 or "Suspicious" in risk_tier:
        action = "Flag as suspicious and request step-up verification"

    return (
        "1. Fraud Summary\n"
        f"- Transaction from {sender} to {receiver} for INR {amount:,.2f} is marked {risk_tier}.\n"
        f"- Combined risk score is {score:.2f}, suggesting elevated fraud likelihood.\n\n"
        "2. Model Breakdown\n"
        f"- Fraud probability: {fraud_prob:.2f}\n"
        f"- Isolation score: {iso_score:.2f}\n"
        f"- Reconstruction error: {recon_error:.2f}\n\n"
        "3. Transaction Pattern\n"
        "- Pattern indicates potentially abnormal behavior compared to usual payment activity.\n\n"
        "4. Network Context\n"
        "- Additional graph-based correlation is recommended to detect mule-chain or rapid forwarding risk.\n\n"
        "5. Recommended Actions\n"
        f"- {action}\n"
        "- Capture analyst decision and feed outcome into retraining/threshold tuning loop."
    )


# -----------------------------
# Call GenAI Service
# -----------------------------
def get_explanation(txn):
    for url in _build_genai_candidates():
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.post(
                    url,
                    json=txn,
                    stream=True,
                    timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
                )

                if response.status_code == 200:
                    logging.info(f"✅ GenAI response received from {url}")
                    return stream_wrapper(response)

                logging.warning(f"⚠️ GenAI failed | url={url} status={response.status_code}")

            except requests.exceptions.Timeout:
                logging.error(f"⏳ Timeout | url={url} attempt={attempt}")
            except Exception as e:
                logging.error(f"❌ GenAI error | url={url} attempt={attempt}: {e}")

            time.sleep(1)

    fallback_text = _local_explanation(txn)

    def fallback():
        yield fallback_text

    return fallback()
