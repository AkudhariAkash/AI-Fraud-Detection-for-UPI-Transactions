from kafka import KafkaConsumer, KafkaProducer
import json
import logging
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
# Config
# -----------------------------
KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")
RETRIES = 3

# ❌ DO NOT create at import
producer = None


# -----------------------------
# Producer (Lazy + Retry)
# -----------------------------
def get_producer():
    global producer

    if producer is not None:
        return producer

    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                retries=5,
                acks="all",
                linger_ms=10
            )
            logging.info("✅ Kafka Producer Connected")
            return producer

        except Exception as e:
            logging.error(f"❌ Kafka not ready: {e}")
            time.sleep(5)


# -----------------------------
# Send Message (Safe + Retry)
# -----------------------------
def send(topic, data):
    global producer

    for attempt in range(1, RETRIES + 1):
        try:
            if producer is None:
                producer = get_producer()

            producer.send(topic, data)
            logging.info(f"📤 Sent to {topic}")
            return True

        except Exception as e:
            logging.error(f"❌ Send failed (attempt {attempt}): {e}")

            # reset producer → force reconnect
            producer = None
            time.sleep(1)

    return False


# -----------------------------
# Consumer (Lazy + Retry)
# -----------------------------
def create_consumer(topic, group_id=None):
    while True:
        try:
            consumer = KafkaConsumer(
                topic,
                bootstrap_servers=[KAFKA_BROKER],
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                auto_offset_reset="latest",
                enable_auto_commit=(group_id is not None),
                group_id=group_id,
                consumer_timeout_ms=1000
            )

            logging.info(f"✅ Consumer connected: {topic}")
            return consumer

        except Exception as e:
            logging.error(f"❌ Kafka consumer failed: {e}")
            time.sleep(5)
