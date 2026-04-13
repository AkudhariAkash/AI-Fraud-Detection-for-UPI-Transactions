# feature-service/device.py

from redis_client import redis_client
import logging

# Optional: device history expiry (7 days)
DEVICE_TTL = 7 * 24 * 60 * 60


def device_features(vpa, device_id):
    """
    Compute device-based fraud features.
    """

    try:
        key = f"device:{vpa}"

        # -----------------------------
        # Fetch known devices
        # -----------------------------
        known_devices = redis_client.smembers(key) or set()

        # Convert to Python set (safety)
        known_devices = set(known_devices)

        # -----------------------------
        # Feature calculations
        # -----------------------------
        is_new_device = int(device_id not in known_devices)
        device_count = len(known_devices)

        # Risk score (more devices → more suspicious)
        device_risk_score = min(device_count / 5, 1.0)

        # -----------------------------
        # Update Redis (pipeline for performance)
        # -----------------------------
        pipe = redis_client.pipeline()

        pipe.sadd(key, device_id)
        pipe.expire(key, DEVICE_TTL)

        pipe.execute()

        return {
            "is_new_device": is_new_device,
            "device_count": device_count,
            "device_risk_score": device_risk_score
        }

    except Exception as e:
        logging.error(f"❌ Device feature error: {e}")

        # Fallback (safe defaults)
        return {
            "is_new_device": 0,
            "device_count": 0,
            "device_risk_score": 0.0
        }