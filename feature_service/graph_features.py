# feature-service/graph_features.py

from redis_client import redis_client
import logging

# Optional TTL (7 days)
GRAPH_TTL = 7 * 24 * 60 * 60


def graph_features(sender, receiver):
    """
    Compute graph/network-based fraud features.
    """

    try:
        sender_key = f"graph:out:{sender}"
        receiver_key = f"graph:in:{receiver}"

        # -----------------------------
        # Get connections
        # -----------------------------
        sender_neighbors = redis_client.smembers(sender_key) or set()
        receiver_neighbors = redis_client.smembers(receiver_key) or set()

        sender_neighbors = set(sender_neighbors)
        receiver_neighbors = set(receiver_neighbors)

        # -----------------------------
        # Graph metrics
        # -----------------------------
        out_degree = len(sender_neighbors)
        in_degree = len(receiver_neighbors)

        # Approx PageRank proxy (normalized degree)
        pagerank_sender = min(out_degree / 10, 1.0)
        pagerank_receiver = min(in_degree / 10, 1.0)

        # Detect suspicious patterns
        is_hub_sender = int(out_degree > 10)          # sending to many accounts
        is_sink_receiver = int(in_degree > 10)        # receiving from many accounts

        # Possible mule chain: new sender → high receiver activity
        is_suspicious_cluster = int(
            out_degree < 2 and in_degree > 5
        )

        # -----------------------------
        # Update graph
        # -----------------------------
        pipe = redis_client.pipeline()

        pipe.sadd(sender_key, receiver)
        pipe.sadd(receiver_key, sender)

        pipe.expire(sender_key, GRAPH_TTL)
        pipe.expire(receiver_key, GRAPH_TTL)

        pipe.execute()

        return {
            "sender_out_degree": out_degree,
            "receiver_in_degree": in_degree,
            "pagerank_sender": pagerank_sender,
            "pagerank_receiver": pagerank_receiver,
            "is_hub_sender": is_hub_sender,
            "is_sink_receiver": is_sink_receiver,
            "is_suspicious_cluster": is_suspicious_cluster
        }

    except Exception as e:
        logging.error(f"❌ Graph feature error: {e}")

        return {
            "sender_out_degree": 0,
            "receiver_in_degree": 0,
            "pagerank_sender": 0.0,
            "pagerank_receiver": 0.0,
            "is_hub_sender": 0,
            "is_sink_receiver": 0,
            "is_suspicious_cluster": 0
        }