import argparse
import os
import random
import uuid
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import execute_values


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "dbname": os.getenv("DB_NAME", "upi_fraud"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": int(os.getenv("DB_PORT", "5432")),
}


def random_vpa():
    user = random.choice(
        ["rahul", "amit", "suresh", "neha", "priya", "aniket", "vendor", "store", "payee"]
    )
    suffix = random.randint(1000, 9999)
    handle = random.choice(["ybl", "ibl", "okhdfc", "oksbi"])
    return f"{user}{suffix}@{handle}"


def generate_row(is_fraud: bool):
    txn_id = str(uuid.uuid4())
    now = datetime.utcnow()
    ts = now - timedelta(minutes=random.randint(0, 180))

    if is_fraud:
        amount = round(random.uniform(35000, 250000), 2)
        fraud_type = random.choice(["mule_chain", "rapid_forwarding", "new_device_takeover"])
        txn_count_1min = random.randint(6, 20)
        txn_count_5min = random.randint(15, 60)
        txn_count_1hr = random.randint(45, 220)
        amount_sum_1hr = amount * random.uniform(2.5, 8.5)
        amount_zscore = random.uniform(3.0, 9.0)
        amount_vs_avg = random.uniform(2.0, 8.0)
        is_new_device = 1
        geo_risk = random.uniform(0.55, 1.0)
        is_geo_anomaly = 1
        chain_length = random.randint(3, 8)
        fraud_proximity = random.randint(1, 3)
        merchant_risk = random.uniform(0.6, 1.0)
        pagerank_sender = random.uniform(0.3, 1.0)
        pagerank_receiver = random.uniform(0.3, 1.0)
    else:
        amount = round(random.uniform(20, 12000), 2)
        fraud_type = "none"
        txn_count_1min = random.randint(0, 3)
        txn_count_5min = random.randint(1, 10)
        txn_count_1hr = random.randint(2, 45)
        amount_sum_1hr = amount * random.uniform(1.0, 3.0)
        amount_zscore = random.uniform(0.0, 1.8)
        amount_vs_avg = random.uniform(0.2, 2.0)
        is_new_device = random.choice([0, 1])
        geo_risk = random.uniform(0.0, 0.45)
        is_geo_anomaly = 0 if geo_risk < 0.35 else 1
        chain_length = random.randint(0, 2)
        fraud_proximity = 0
        merchant_risk = random.uniform(0.0, 0.55)
        pagerank_sender = random.uniform(0.0, 0.45)
        pagerank_receiver = random.uniform(0.0, 0.45)

    transaction = (
        txn_id,
        random_vpa(),
        random_vpa(),
        amount,
        f"device_{random.randint(1000, 999999)}",
        random.choice(["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Pune"]),
        ts,
        1 if is_fraud else 0,
        fraud_type,
    )

    hour = ts.hour
    feature = (
        txn_id,
        txn_count_1min,
        txn_count_5min,
        txn_count_1hr,
        amount_sum_1hr,
        amount_zscore,
        amount_vs_avg,
        1 if int(amount) % 100 == 0 else 0,
        hour,
        ts.weekday(),
        1 if ts.weekday() >= 5 else 0,
        1 if hour < 5 or hour > 22 else 0,
        is_new_device,
        random.randint(1, 8),
        random.uniform(1, 1200),
        1 if random.random() < 0.2 else 0,
        merchant_risk,
        geo_risk,
        is_geo_anomaly,
        pagerank_sender,
        pagerank_receiver,
        random.randint(1, 25),
        1 if chain_length >= 4 else 0,
        chain_length,
        fraud_proximity,
    )

    return transaction, feature


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fraud", type=int, default=2500)
    parser.add_argument("--legit", type=int, default=2500)
    args = parser.parse_args()

    tx_rows = []
    feature_rows = []

    for _ in range(args.fraud):
        t, f = generate_row(True)
        tx_rows.append(t)
        feature_rows.append(f)

    for _ in range(args.legit):
        t, f = generate_row(False)
        tx_rows.append(t)
        feature_rows.append(f)

    random.shuffle(tx_rows)
    feature_map = {row[0]: row for row in feature_rows}
    feature_rows = [feature_map[row[0]] for row in tx_rows]

    conn = psycopg2.connect(**DB_CONFIG)
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            execute_values(
                cur,
                """
                INSERT INTO public.transactions (
                    txn_id, sender_vpa, receiver_vpa, amount, device_id, city, timestamp, fraud_label, fraud_type
                ) VALUES %s
                ON CONFLICT (txn_id) DO NOTHING
                """,
                tx_rows,
                page_size=1000,
            )

            execute_values(
                cur,
                """
                INSERT INTO public.features (
                    txn_id, txn_count_1min, txn_count_5min, txn_count_1hr, amount_sum_1hr,
                    amount_zscore, amount_vs_avg, is_round, hour, day, is_weekend, is_night,
                    is_new_device, device_count, vpa_age_days, is_merchant, merchant_risk,
                    geo_risk, is_geo_anomaly, pagerank_sender, pagerank_receiver, community_id,
                    is_star, chain_length, fraud_proximity
                ) VALUES %s
                ON CONFLICT (txn_id) DO UPDATE SET
                    txn_count_1min = EXCLUDED.txn_count_1min,
                    txn_count_5min = EXCLUDED.txn_count_5min,
                    txn_count_1hr = EXCLUDED.txn_count_1hr,
                    amount_sum_1hr = EXCLUDED.amount_sum_1hr,
                    amount_zscore = EXCLUDED.amount_zscore,
                    amount_vs_avg = EXCLUDED.amount_vs_avg,
                    is_round = EXCLUDED.is_round,
                    hour = EXCLUDED.hour,
                    day = EXCLUDED.day,
                    is_weekend = EXCLUDED.is_weekend,
                    is_night = EXCLUDED.is_night,
                    is_new_device = EXCLUDED.is_new_device,
                    device_count = EXCLUDED.device_count,
                    vpa_age_days = EXCLUDED.vpa_age_days,
                    is_merchant = EXCLUDED.is_merchant,
                    merchant_risk = EXCLUDED.merchant_risk,
                    geo_risk = EXCLUDED.geo_risk,
                    is_geo_anomaly = EXCLUDED.is_geo_anomaly,
                    pagerank_sender = EXCLUDED.pagerank_sender,
                    pagerank_receiver = EXCLUDED.pagerank_receiver,
                    community_id = EXCLUDED.community_id,
                    is_star = EXCLUDED.is_star,
                    chain_length = EXCLUDED.chain_length,
                    fraud_proximity = EXCLUDED.fraud_proximity
                """,
                feature_rows,
                page_size=1000,
            )

        conn.commit()
        print(
            f"Inserted synthetic training rows: fraud={args.fraud}, legitimate={args.legit}, total={args.fraud + args.legit}"
        )
    finally:
        conn.close()


if __name__ == "__main__":
    main()
