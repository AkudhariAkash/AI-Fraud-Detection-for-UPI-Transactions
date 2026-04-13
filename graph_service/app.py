# graph-service/app.py

from kafka import KafkaConsumer, KafkaProducer
import json
import logging
import time
import signal
import sys
import os

from graph_builder import TransactionGraph
from pagerank import compute_pagerank
from community_detection import detect_communities
from chain_detection import detect_chain
from star_detection import detect_star_pattern
from fraud_proximity import fraud_distance

# =========================
# Logging
# =========================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# =========================
# KAFKA CONFIG
# =========================
KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")

INPUT_TOPIC = os.getenv("GRAPH_INPUT_TOPIC", "scored_transactions")
OUTPUT_TOPIC = os.getenv("GRAPH_OUTPUT_TOPIC", "graph_enriched_transactions")

# =========================
# GLOBAL OBJECTS
# =========================
graph_obj = TransactionGraph(max_nodes=10000)  # 🔥 prevent memory explosion
known_fraud_nodes = set()
running = True

# =========================
# KAFKA CONSUMER
# =========================
def create_consumer():
    while True:
        try:
            consumer = KafkaConsumer(
                INPUT_TOPIC,
                bootstrap_servers=[KAFKA_BROKER],
                auto_offset_reset="latest",
                enable_auto_commit=True,
                group_id="graph-group",
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                consumer_timeout_ms=1000,
            )
            logging.info("Graph consumer connected")
            return consumer
        except Exception as exc:
            logging.error(f"Graph consumer connection failed: {exc}")
            time.sleep(5)

# =========================
# KAFKA PRODUCER
# =========================
def create_producer():
    while True:
        try:
            producer = KafkaProducer(
                bootstrap_servers=[KAFKA_BROKER],
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                linger_ms=5,
                retries=3,
            )
            logging.info("Graph producer connected")
            return producer
        except Exception as exc:
            logging.error(f"Graph producer connection failed: {exc}")
            time.sleep(5)


consumer = create_consumer()
producer = create_producer()

# =========================
# GRACEFUL SHUTDOWN
# =========================
def shutdown(sig, frame):
    global running
    logging.info("🛑 Shutting down graph service...")
    running = False
    producer.flush()
    producer.close()
    consumer.close()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# =========================
# PROCESS FUNCTION
# =========================
def process(txn):
    try:
        sender = txn.get("sender")
        receiver = txn.get("receiver")

        if not sender or not receiver:
            return None

        # -------------------------
        # Update Graph
        # -------------------------
        graph_obj.add_transaction(
            sender,
            receiver,
            txn.get("amount", 0),
            txn.get("timestamp")
        )

        graph = graph_obj.get_graph()

        # -------------------------
        # Graph Features
        # -------------------------
        pagerank_scores = compute_pagerank(graph)
        communities = detect_communities(graph)
        chains = detect_chain(graph, sender)
        stars = detect_star_pattern(graph)
        proximity = fraud_distance(graph, receiver, known_fraud_nodes)

        # -------------------------
        # Update fraud nodes
        # -------------------------
        if txn.get("risk_tier") in ["High-Risk", "Block"]:
            known_fraud_nodes.add(receiver)

        # -------------------------
        # Attach features
        # -------------------------
        txn["graph_features"] = {
            "pagerank_sender": pagerank_scores.get(sender, 0.0),
            "pagerank_receiver": pagerank_scores.get(receiver, 0.0),
            "community_id": communities.get(sender, -1),
            "is_star": int(receiver in stars),
            "chain_length": len(chains),
            "fraud_proximity": float(proximity)
        }

        return txn

    except Exception as e:
        logging.error(f"❌ Processing error: {e}")
        return None

# =========================
# MAIN LOOP
# =========================
def run():
    logging.info("🚀 Graph Service Started...")

    count = 0
    last_time = time.time()

    while running:
        try:
            for msg in consumer:
                txn = msg.value

                enriched = process(txn)

                if enriched:
                    producer.send(OUTPUT_TOPIC, enriched)

                count += 1

                # -------------------------
                # TPS Logging
                # -------------------------
                if count % 1000 == 0:
                    now = time.time()
                    tps = 1000 / (now - last_time + 1e-6)
                    logging.info(f"Processed {count} txns | TPS: {tps:.2f}")
                    last_time = now

        except Exception as e:
            logging.error(f"❌ Loop error: {e}")
            time.sleep(2)

# =========================
# ENTRY POINT
# =========================
if __name__ == "__main__":
    run()
