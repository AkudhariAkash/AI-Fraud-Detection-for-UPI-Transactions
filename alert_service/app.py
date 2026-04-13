from kafka import KafkaConsumer
import json
import logging
import os
import time

from db import insert_alert
from kafka_producer import send, flush
from retry import retry_request
from webhook_client import send_block, send_hold

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")
INPUT_TOPIC = os.getenv("ALERT_INPUT_TOPIC", "graph_enriched_transactions")
ALERT_TOPIC = os.getenv("ALERT_OUTPUT_TOPIC", "fraud_alerts")
DLQ_TOPIC = os.getenv("ALERT_DLQ_TOPIC", "fraud_alerts_dlq")


def create_consumer():
    while True:
        try:
            consumer = KafkaConsumer(
                INPUT_TOPIC,
                bootstrap_servers=[KAFKA_BROKER],
                group_id="alert-group",
                auto_offset_reset="latest",
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                consumer_timeout_ms=1000,
            )
            logging.info("Alert consumer connected")
            return consumer
        except Exception as exc:
            logging.error(f"Alert consumer connection failed: {exc}")
            time.sleep(5)


def should_alert(txn):
    return txn.get("risk_tier") in {"Suspicious", "High-Risk", "Block"}


def route_gateway_action(txn):
    tier = txn.get("risk_tier")
    if tier == "Block":
        return retry_request(send_block, txn, DLQ_TOPIC)
    if tier in {"Suspicious", "High-Risk"}:
        return retry_request(send_hold, txn, DLQ_TOPIC)
    return True


def run():
    logging.info("Alert service starting")
    consumer = create_consumer()
    count = 0

    while True:
        try:
            for msg in consumer:
                txn = msg.value
                if not should_alert(txn):
                    continue

                insert_alert(txn, status="OPEN")
                route_gateway_action(txn)

                # Push to backend stream + analyst queue
                send(ALERT_TOPIC, txn)

                count += 1
                if count % 500 == 0:
                    flush()
                    logging.info(f"Alerted {count} transactions")
        except Exception as exc:
            logging.error(f"Alert loop error: {exc}")
            time.sleep(2)


if __name__ == "__main__":
    run()
