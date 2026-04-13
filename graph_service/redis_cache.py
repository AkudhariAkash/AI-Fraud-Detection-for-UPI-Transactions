# graph-service/redis_cache.py

import redis
import json
import logging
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
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = 1
GRAPH_KEY = "graph_data"
TTL = 3600  # 1 hour

# -----------------------------
# Redis Client
# -----------------------------
try:
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        db=REDIS_DB,
        decode_responses=True,
        socket_timeout=5,
        socket_connect_timeout=5,
        retry_on_timeout=True
    )

    redis_client.ping()
    logging.info("✅ Redis connected (Graph Service)")

except Exception as e:
    logging.error(f"❌ Redis connection failed: {e}")
    redis_client = None


# -----------------------------
# Cache Full Graph (rare use)
# -----------------------------
def cache_graph(graph_data):
    """
    Store entire graph snapshot (use sparingly)
    """

    try:
        if redis_client is None:
            return

        redis_client.set(
            GRAPH_KEY,
            json.dumps(graph_data),
            ex=TTL
        )

    except Exception as e:
        logging.error(f"❌ Cache graph error: {e}")


# -----------------------------
# Load Full Graph
# -----------------------------
def load_graph():
    try:
        if redis_client is None:
            return {}

        data = redis_client.get(GRAPH_KEY)
        return json.loads(data) if data else {}

    except Exception as e:
        logging.error(f"❌ Load graph error: {e}")
        return {}


# -----------------------------
# Incremental Edge Cache (BEST)
# -----------------------------
def cache_edge(sender, receiver, features):
    """
    Store per-edge features (recommended)
    """

    try:
        if redis_client is None:
            return

        key = f"edge:{sender}:{receiver}"

        redis_client.set(
            key,
            json.dumps(features),
            ex=TTL
        )

    except Exception as e:
        logging.error(f"❌ Cache edge error: {e}")


# -----------------------------
# Get Edge Cache
# -----------------------------
def get_edge(sender, receiver):
    try:
        if redis_client is None:
            return None

        key = f"edge:{sender}:{receiver}"
        data = redis_client.get(key)

        return json.loads(data) if data else None

    except Exception as e:
        logging.error(f"❌ Get edge error: {e}")
        return None


# -----------------------------
# Cache Node Features
# -----------------------------
def cache_node(node, features):
    try:
        if redis_client is None:
            return

        key = f"node:{node}"

        redis_client.set(
            key,
            json.dumps(features),
            ex=TTL
        )

    except Exception as e:
        logging.error(f"❌ Cache node error: {e}")


# -----------------------------
# Get Node Features
# -----------------------------
def get_node(node):
    try:
        if redis_client is None:
            return None

        key = f"node:{node}"
        data = redis_client.get(key)

        return json.loads(data) if data else None

    except Exception as e:
        logging.error(f"❌ Get node error: {e}")
        return None