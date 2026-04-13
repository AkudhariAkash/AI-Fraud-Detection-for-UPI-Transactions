from kafka import KafkaConsumer, KafkaProducer
import json
import logging
import signal
import sys
import time
import os

# ✅ FIXED IMPORTS (absolute)
from inference.predict import predict
from inference.preprocess import preprocess, FEATURE_ORDER
from shap.shap_explainer import get_shap_values
from shap.shap_utils import top_features
from db import save_model_output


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

INPUT_TOPIC = "featured_transactions"
OUTPUT_TOPIC = "model_predictions"
running = True


# -----------------------------
# Graceful Shutdown
# -----------------------------
def shutdown(sig, frame):
    global running
    logging.info("🛑 Shutting down inference service...")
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
                group_id="inference-group",
                auto_offset_reset="latest",
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                session_timeout_ms=30000,
                heartbeat_interval_ms=10000,
                request_timeout_ms=40000,
                consumer_timeout_ms=1000  # 🔥 avoid blocking forever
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
                acks="all"   # 🔥 reliability
            )
            logging.info("✅ Kafka Producer Connected")
            return producer
        except Exception as e:
            logging.error(f"❌ Producer connection failed: {e}")
            time.sleep(5)


# -----------------------------
# Main Loop
# -----------------------------
def run():
    logging.info("🚀 Inference Service Starting...")

    # 🔥 wait for Kafka startup
    time.sleep(5)

    consumer = create_consumer()
    producer = create_producer()

    logging.info("🚀 Inference Service Started...")

    count = 0
    last_log_time = time.time()

    while running:
        try:
            for msg in consumer:
                txn = msg.value

                # -------------------------
                # Prediction
                # -------------------------
                preds = predict(txn)
                txn["predictions"] = preds

                # -------------------------
                # SHAP Explainability
                # -------------------------
                try:
                    X = preprocess(txn.get("features", {}))

                    shap_vals = get_shap_values(X)
                    top_feats = top_features(shap_vals, FEATURE_ORDER)

                    txn["explanations"] = top_feats

                except Exception as e:
                    logging.warning(f"⚠️ SHAP failed: {e}")
                    txn["explanations"] = []

                # -------------------------
                # Routing
                # -------------------------
                producer.send(OUTPUT_TOPIC, txn)
                save_model_output(txn)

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
            logging.error(f"❌ Inference loop error: {e}")
            time.sleep(2)

    producer.flush()
    logging.info("✅ Inference Service Stopped")


# -----------------------------
# Entry Point
# -----------------------------
if __name__ == "__main__":
    run()
