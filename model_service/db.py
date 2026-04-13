import logging
import os

import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def save_model_output(txn):
    txn_id = txn.get("txn_id")
    predictions = txn.get("predictions", {})
    if not txn_id:
        return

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
        fraud_prob = float(predictions.get("fraud_prob", 0.0))
        iso_score = float(predictions.get("iso_score", 0.0))
        recon_error = float(predictions.get("recon_error", 0.0))
        ensemble_score = float(predictions.get("final_score", 0.0))
        risk_tier = "PENDING"

        cursor.execute(
            upsert_query,
            (txn_id, fraud_prob, iso_score, recon_error, ensemble_score, risk_tier),
        )
        conn.commit()
    except Exception as exc:
        logging.error(f"Model output DB write failed: {exc}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
