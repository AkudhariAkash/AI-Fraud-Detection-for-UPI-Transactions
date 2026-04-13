from kafka import KafkaConsumer, KafkaProducer
import json
import time
import logging
import os
import signal
import sys

# ✅ FIXED IMPORTS (use absolute path if inside project)
from ensemble import compute_ensemble_score
from risk_tier import get_risk_tier
from db import update_model_output


# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Kafka Config
# -----------------------------
KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")

INPUT_TOPIC = "model_predictions"
OUTPUT_TOPIC = "scored_transactions"

running = True


# -----------------------------
# Graceful Shutdown
# -----------------------------
def shutdown(sig, frame):
    global running
    logging.info("🛑 Shutting down Ensemble Service...")
    running = False
    sys.exit(0)


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)


# -----------------------------
# Create Consumer (Retry)
# -----------------------------
def create_consumer():
    while True:
        try:
            consumer = KafkaConsumer(
                INPUT_TOPIC,
                bootstrap_servers=[KAFKA_BROKER],
                group_id="ensemble-group",
                auto_offset_reset="latest",
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                session_timeout_ms=30000,
                heartbeat_interval_ms=10000,
                request_timeout_ms=40000,
                consumer_timeout_ms=1000
            )
            logging.info("✅ Kafka Consumer Connected")
            return consumer
        except Exception as e:
            logging.error(f"❌ Consumer connection failed: {e}")
            time.sleep(5)


# -----------------------------
# Create Producer (Retry)
# -----------------------------
def create_producer():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                linger_ms=10,
                retries=5,
                acks="all"
            )
            logging.info("✅ Kafka Producer Connected")
            return producer
        except Exception as e:
            logging.error(f"❌ Producer connection failed: {e}")
            time.sleep(5)


# -----------------------------
# Process Function
# -----------------------------
def process(txn):
    try:
        preds = txn.get("predictions", {})

        # ✅ Ensemble score
        score = compute_ensemble_score(preds)

        # ✅ Risk tier
        tier = get_risk_tier(score)

        txn["ensemble_score"] = float(score)
        txn["risk_tier"] = tier
        update_model_output(txn)

        return txn

    except Exception as e:
        logging.error(f"❌ Processing error: {e}")
        return None


# -----------------------------
# Main Loop
# -----------------------------
def run():
    logging.info("🚀 Ensemble Service Starting...")

    time.sleep(5)  # wait for Kafka

    consumer = create_consumer()
    producer = create_producer()

    logging.info("🚀 Ensemble Service Started...")

    count = 0
    last_log_time = time.time()

    while running:
        try:
            for msg in consumer:
                txn = msg.value

                result = process(txn)

                if result:
                    producer.send(OUTPUT_TOPIC, result)
                    count += 1

                # -------------------------
                # Flush periodically
                # -------------------------
                if count % 500 == 0:
                    producer.flush()

                # -------------------------
                # TPS Logging
                # -------------------------
                if count % 1000 == 0:
                    now = time.time()
                    tps = 1000 / (now - last_log_time + 1e-6)
                    logging.info(f"Processed {count} txns | TPS: {tps:.2f}")
                    last_log_time = now

        except Exception as e:
            logging.error(f"❌ Loop error: {e}")
            time.sleep(2)

    producer.flush()
    logging.info("✅ Ensemble Service Stopped")


# -----------------------------
# Entry Point
# -----------------------------
if __name__ == "__main__":
    run()
