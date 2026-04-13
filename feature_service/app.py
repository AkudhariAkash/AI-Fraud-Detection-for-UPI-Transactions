# feature-service/app.py

from kafka import KafkaConsumer, KafkaProducer
import json
import logging
import time
import uuid
import os
from datetime import datetime

from db import execute_query

from velocity import update_velocity, get_velocity_features
from amount import compute_amount_features
from temporal import temporal_features
from device import device_features
from vpa import vpa_features
from merchant import merchant_features
from geo import geo_features
from graph_features import graph_features

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")
INPUT_TOPIC = os.getenv("INPUT_TOPIC", "upi_transactions")
OUTPUT_TOPIC = os.getenv("OUTPUT_TOPIC", "featured_transactions")

# -----------------------------
# Save to DB (FINAL FIXED)
# -----------------------------
def save_to_db(txn):
    try:
        txn_id = txn.get("txn_id") or str(uuid.uuid4())
        txn["txn_id"] = txn_id

        timestamp = txn.get("timestamp")

        # ✅ Convert timestamp
        if isinstance(timestamp, (int, float)):
            timestamp = datetime.fromtimestamp(timestamp)

        # -------------------------
        # Insert TRANSACTION
        # -------------------------
        txn_query = """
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

        execute_query(txn_query, (
            txn_id,
            txn.get("sender"),
            txn.get("receiver"),
            txn.get("amount"),
            txn.get("device_id"),
            txn.get("city"),
            timestamp,
            txn.get("fraud_label", 0),
            txn.get("fraud_type"),
        ))

        # -------------------------
        # Insert FEATURES
        # -------------------------
        features = txn.get("features", {})

        if features:
            execute_query("DELETE FROM public.features WHERE txn_id = %s", (txn_id,))

            feature_query = """
            INSERT INTO public.features
            (txn_id, txn_count_1min, txn_count_5min, txn_count_1hr,
             amount_sum_1hr, amount_zscore, amount_vs_avg, is_round,
             hour, day, is_weekend, is_night,
             is_new_device, device_count, vpa_age_days,
             is_merchant, merchant_risk,
             geo_risk, is_geo_anomaly,
             pagerank_sender, pagerank_receiver,
             community_id, is_star, chain_length, fraud_proximity)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s,
                    %s, %s, %s, %s)
            """

            execute_query(feature_query, (
                txn_id,
                features.get("txn_count_1min", 0),
                features.get("txn_count_5min", 0),
                features.get("txn_count_1hr", 0),
                features.get("amount_sum_1hr", 0),
                features.get("amount_zscore", 0),
                features.get("amount_vs_avg", 0),
                features.get("is_round", 0),
                features.get("hour", 0),
                features.get("day", 0),
                features.get("is_weekend", 0),
                features.get("is_night", 0),
                features.get("is_new_device", 0),
                features.get("device_count", 0),
                features.get("vpa_age_days", 0),
                features.get("is_merchant", 0),
                features.get("merchant_risk", 0),
                features.get("geo_risk", 0),
                features.get("is_geo_anomaly", 0),
                features.get("pagerank_sender", 0),
                features.get("pagerank_receiver", 0),
                features.get("community_id", 0),
                features.get("is_star", 0),
                features.get("chain_length", 0),
                features.get("fraud_proximity", 0)
            ))

    except Exception as e:
        logging.error(f"❌ DB insert error: {e}")

# -----------------------------
# Kafka Consumer
# -----------------------------
def create_consumer():
    while True:
        try:
            consumer = KafkaConsumer(
                INPUT_TOPIC,
                bootstrap_servers=[KAFKA_BROKER],
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset="latest",
                enable_auto_commit=True,
                group_id="feature-group"
            )
            logging.info("✅ Kafka Consumer Connected")
            return consumer
        except Exception as e:
            logging.error(f"❌ Kafka not ready: {e}")
            time.sleep(5)

# -----------------------------
# Kafka Producer
# -----------------------------
def create_producer():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8")
            )
            logging.info("✅ Kafka Producer Connected")
            return producer
        except Exception as e:
            logging.error(f"❌ Producer not ready: {e}")
            time.sleep(5)

# -----------------------------
# Feature Processing
# -----------------------------
def process(txn):
    try:
        if not txn.get("txn_id"):
            txn["txn_id"] = str(uuid.uuid4())

        sender = txn.get("sender")
        receiver = txn.get("receiver")
        amount = txn.get("amount", 0)
        timestamp = txn.get("timestamp")
        device_id = txn.get("device_id")
        city = txn.get("city")

        features = {}

        update_velocity(sender, amount)
        features.update(get_velocity_features(sender))
        features.update(compute_amount_features(amount, {}))
        features.update(temporal_features(timestamp))
        features.update(device_features(sender, device_id))
        features.update(vpa_features(sender))
        features.update(merchant_features(receiver))
        features.update(geo_features(sender, city))
        features.update(graph_features(sender, receiver))

        txn["features"] = features
        return txn

    except Exception as e:
        logging.error(f"❌ Feature error: {e}")
        return None

# -----------------------------
# Main Runner
# -----------------------------
def run():
    logging.info("🚀 Feature Service Starting...")

    time.sleep(5)

    consumer = create_consumer()
    producer = create_producer()

    logging.info("🚀 Feature Service Started...")

    count = 0

    for msg in consumer:
        txn = msg.value

        enriched = process(txn)

        if enriched:
            producer.send(OUTPUT_TOPIC, enriched)
            save_to_db(enriched)

            count += 1
            if count % 1000 == 0:
                logging.info(f"Processed {count} transactions")

# -----------------------------
# Entry
# -----------------------------
if __name__ == "__main__":
    run()
