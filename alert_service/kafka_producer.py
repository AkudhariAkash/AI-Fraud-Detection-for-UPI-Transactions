from kafka import KafkaProducer
import json
import logging
import signal
import sys
import time
import os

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

producer = None


# -----------------------------
# Create Producer (Retry)
# -----------------------------
def create_producer():
    while True:
        try:
            p = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                linger_ms=10,
                retries=5,
                acks="all",
                request_timeout_ms=20000
            )

            logging.info("✅ Kafka Producer Connected")
            return p

        except Exception as e:
            logging.error(f"❌ Producer connection failed: {e}")
            time.sleep(5)


# -----------------------------
# Send Function
# -----------------------------
def send(topic, data):
    global producer

    try:
        # 🔥 Lazy init + auto recovery
        if producer is None:
            producer = create_producer()

        future = producer.send(topic, data)

        # Success callback
        future.add_callback(
            lambda meta: logging.debug(
                f"Sent → {meta.topic} | p={meta.partition} | offset={meta.offset}"
            )
        )

        # Error callback
        future.add_errback(
            lambda err: logging.error(f"❌ Send failed: {err}")
        )

    except Exception as e:
        logging.error(f"❌ Kafka send error: {e}")

        # 🔥 Reset producer to retry next time
        producer = None


# -----------------------------
# Flush
# -----------------------------
def flush():
    global producer

    try:
        if producer:
            producer.flush()
            logging.info("✅ Producer flushed")
    except Exception as e:
        logging.error(f"❌ Flush error: {e}")


# -----------------------------
# Graceful Shutdown
# -----------------------------
def shutdown(sig, frame):
    logging.info("🛑 Shutting down Kafka Producer...")

    flush()

    if producer:
        producer.close()

    sys.exit(0)


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)