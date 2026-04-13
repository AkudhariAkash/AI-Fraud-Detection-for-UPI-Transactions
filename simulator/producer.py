# simulator/producer.py

from kafka import KafkaProducer
import json
import time
import logging
import signal

from config import *
from vpa_generator import generate_vpa_pool
from txn_generator import generate_txn

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config
# -----------------------------
TXN_LIMIT = None   # 👉 set 10000 for testing
running = True

# -----------------------------
# Graceful Shutdown
# -----------------------------
def shutdown(sig, frame):
    global running
    logging.info("🛑 Stopping producer safely...")
    running = False

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# -----------------------------
# Kafka Producer (Robust)
# -----------------------------
def create_producer():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                linger_ms=5,
                batch_size=16384,
                retries=5,
                acks="all"
            )
            logging.info("✅ Kafka Producer Connected")
            return producer
        except Exception as e:
            logging.error(f"❌ Kafka not ready: {e}")
            time.sleep(5)

# -----------------------------
# Delivery Callback (optional)
# -----------------------------
def on_send_success(record_metadata):
    pass  # keep silent for performance

def on_send_error(excp):
    logging.error(f"❌ Kafka send failed: {excp}")

# -----------------------------
# Producer Runner
# -----------------------------
def run_producer():
    logging.info("🚀 Starting UPI Transaction Simulator...")

    producer = create_producer()

    vpas = generate_vpa_pool(TOTAL_VPAS)

    history = {}
    device_history = {}

    total_txn = 0
    start_time = time.time()

    sleep_time = 1 / TXN_RATE_PER_SEC if TXN_RATE_PER_SEC > 0 else 0

    try:
        while running:
            txn = generate_txn(vpas, history, device_history)

            # send async with callback
            producer.send(TOPIC, txn)\
                .add_callback(on_send_success)\
                .add_errback(on_send_error)

            total_txn += 1

            if sleep_time > 0:
                time.sleep(sleep_time)

            # logging every 1000
            if total_txn % 1000 == 0:
                elapsed = time.time() - start_time
                tps = total_txn / elapsed if elapsed > 0 else 0
                logging.info(f"Generated {total_txn} transactions | TPS: {tps:.2f}")

            # optional limit
            if TXN_LIMIT and total_txn >= TXN_LIMIT:
                logging.info(f"🎯 Reached limit: {TXN_LIMIT}")
                break

        logging.info("🛑 Producer loop stopped")

    except Exception as e:
        logging.error(f"❌ Producer error: {e}")

    finally:
        try:
            producer.flush()
            producer.close()
        except:
            pass

        logging.info("✅ Producer closed safely")

# -----------------------------
# Entry Point
# -----------------------------
if __name__ == "__main__":
    run_producer()