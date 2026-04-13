# feature-service/redis_client.py

import redis
import logging
import os

# -----------------------------
# Logging Setup
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Redis Config
# -----------------------------
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))

# -----------------------------
# Create Redis Client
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

    # -----------------------------
    # Test Connection
    # -----------------------------
    redis_client.ping()
    logging.info("✅ Redis connected successfully")

except Exception as e:
    logging.error(f"❌ Redis connection failed: {e}")
    redis_client = None
