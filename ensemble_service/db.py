import os
import logging
from datetime import datetime

import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def _normalize_timestamp(value):
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return value


def update_model_output(txn):
    txn_id = txn.get("txn_id")
    if not txn_id:
        return

    txn_upsert_query = """
    INSERT INTO public.transactions
    (txn_id, sender_vpa, receiver_vpa, amount, device_id, city, timestamp, fraud_label, fraud_type)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (txn_id) DO UPDATE SET
      sender_vpa = EXCLUDED.sender_vpa,
      receiver_vpa = EXCLUDED.receiver_vpa,
      amount = EXCLUDED.amount,
      device_id = EXCLUDED.device_id,
      city = EXCLUDED.city,
      timestamp = EXCLUDED.timestamp,
      fraud_label = EXCLUDED.fraud_label,
      fraud_type = EXCLUDED.fraud_type
    """

    upsert_query = """
    INSERT INTO public.model_outputs
    (txn_id, fraud_prob, iso_score, recon_error, ensemble_score, risk_tier)
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT (txn_id) DO UPDATE SET
      fraud_prob = EXCLUDED.fraud_prob,
      iso_score = EXCLUDED.iso_score,
      recon_error = EXCLUDED.recon_error,
      ensemble_score = EXCLUDED.ensemble_score,
      risk_tier = EXCLUDED.risk_tier
    """

    preds = txn.get("predictions", {})

    conn = None
    cursor = None
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            database=os.getenv("DB_NAME", "upi_fraud"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            port=int(os.getenv("DB_PORT", "5432")),
        )
        cursor = conn.cursor()
        fraud_prob = float(preds.get("fraud_prob", 0.0))
        iso_score = float(preds.get("iso_score", 0.0))
        recon_error = float(preds.get("recon_error", 0.0))
        ensemble_score = float(txn.get("ensemble_score", 0.0))
        risk_tier = txn.get("risk_tier", "Unknown")
        timestamp = _normalize_timestamp(txn.get("timestamp"))

        cursor.execute(
            txn_upsert_query,
            (
                txn_id,
                txn.get("sender"),
                txn.get("receiver"),
                float(txn.get("amount", 0.0) or 0.0),
                txn.get("device_id"),
                txn.get("city"),
                timestamp,
                int(txn.get("fraud_label", 0) or 0),
                txn.get("fraud_type"),
            ),
        )

        cursor.execute(
            upsert_query,
            (txn_id, fraud_prob, iso_score, recon_error, ensemble_score, risk_tier),
        )
        conn.commit()
    except Exception as exc:
        logging.error(f"Ensemble DB update failed: {exc}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
