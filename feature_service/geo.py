# feature-service/geo.py

from redis_client import redis_client
import logging

# -----------------------------
# Config
# -----------------------------
GEO_TTL = 7 * 24 * 60 * 60  # 7 days

# -----------------------------
# Geo Features
# -----------------------------
def geo_features(vpa, city):
    """
    Compute geo-based fraud features using user location history.
    """

    try:
        # -----------------------------
        # Safety checks
        # -----------------------------
        if redis_client is None:
            return {
                "is_new_city": 0,
                "city_count": 0,
                "geo_risk_score": 0.0,
                "is_geo_anomaly": 0
            }

        if not vpa or not city:
            return {
                "is_new_city": 0,
                "city_count": 0,
                "geo_risk_score": 0.0,
                "is_geo_anomaly": 0
            }

        key = f"geo:{vpa}"

        # -----------------------------
        # Fetch known cities
        # -----------------------------
        known_cities = redis_client.smembers(key) or set()
        known_cities = set(known_cities)

        # -----------------------------
        # Feature calculations
        # -----------------------------
        is_new_city = int(city not in known_cities)
        city_count = len(known_cities)

        # Geo risk: more cities → more suspicious
        geo_risk = min(city_count / 5.0, 1.0)

        # Strong anomaly: new city after multiple locations
        is_geo_anomaly = int(is_new_city and city_count >= 2)

        # -----------------------------
        # Update Redis
        # -----------------------------
        pipe = redis_client.pipeline()
        pipe.sadd(key, city)
        pipe.expire(key, GEO_TTL)
        pipe.execute()

        return {
            "is_new_city": is_new_city,
            "city_count": city_count,
            "geo_risk_score": geo_risk,
            "is_geo_anomaly": is_geo_anomaly
        }

    except Exception as e:
        logging.error(f"❌ Geo feature error: {e}")

        return {
            "is_new_city": 0,
            "city_count": 0,
            "geo_risk_score": 0.0,
            "is_geo_anomaly": 0
        }