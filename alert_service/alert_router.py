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
running = True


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
# Delivery Callback
# -----------------------------
def on_send_success(record_metadata):
    logging.debug(
        f"Sent → topic={record_metadata.topic}, "
        f"partition={record_metadata.partition}, "
        f"offset={record_metadata.offset}"
    )


def on_send_error(excp):
    logging.error(f"❌ Kafka send failed: {excp}")


# -----------------------------
# Send Function
# -----------------------------
def send(topic, data):
    global producer

    try:
        if producer is None:
            producer = create_producer()

        future = producer.send(topic, data)

        future.add_callback(on_send_success)
        future.add_errback(on_send_error)

    except Exception as e:
        logging.error(f"❌ Kafka send error: {e}")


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
    global running
    logging.info("🛑 Shutting down alert service...")
    running = False

    flush()

    if producer:
        producer.close()

    sys.exit(0)


signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)