# gateway-simulator/failure_simulator.py

import random
import logging
import time
import os
from fastapi import HTTPException

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Config (ENV supported)
# -----------------------------
FAILURE_RATE = float(os.getenv("FAILURE_RATE", 0.02))   # 2%
LATENCY_RATE = float(os.getenv("LATENCY_RATE", 0.05))   # 5%
MAX_DELAY = float(os.getenv("MAX_DELAY", 1.5))          # seconds


# -----------------------------
# Failure Simulator
# -----------------------------
def simulate_failure():
    """
    Simulate real-world gateway issues:
    - random failures
    - latency spikes
    """

    try:
        r = random.random()

        # -------------------------
        # Simulate latency
        # -------------------------
        if r < LATENCY_RATE:
            delay = random.uniform(0.2, MAX_DELAY)
            logging.warning(f"⏳ Simulated latency: {delay:.2f}s")
            time.sleep(delay)

        # -------------------------
        # Simulate failures
        # -------------------------
        r = random.random()

        if r < FAILURE_RATE:
            error_type = random.choice([
                "timeout",
                "server_error",
                "service_unavailable"
            ])

            logging.error(f"❌ Simulated failure: {error_type}")

            if error_type == "timeout":
                raise HTTPException(status_code=504, detail="Gateway Timeout")

            elif error_type == "server_error":
                raise HTTPException(status_code=500, detail="Internal Gateway Error")

            else:
                raise HTTPException(status_code=503, detail="Service Unavailable")

    except HTTPException:
        raise

    except Exception as e:
        logging.error(f"❌ Failure simulator error: {e}")