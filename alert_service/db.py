import os
import logging

import psycopg2

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def insert_alert(txn, status="OPEN"):
    txn_id = txn.get("txn_id")
    risk_tier = txn.get("risk_tier", "Unknown")
    if not txn_id:
        return

    query = """
    INSERT INTO public.alerts (txn_id, risk_tier, status)
    VALUES (%s, %s, %s)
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
        cursor.execute(query, (txn_id, risk_tier, status))
        conn.commit()
    except Exception as exc:
        logging.error(f"Alert DB write failed: {exc}")
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
