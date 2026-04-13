# graph-service/star_detection.py

import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# -----------------------------
# Detect Star Pattern
# -----------------------------
def detect_star_pattern(
    graph,
    threshold=20,
    weight_threshold=10000,
    max_nodes=5000
):
    """
    Detect star patterns (fraud hubs)

    Args:
        graph: NetworkX graph
        threshold: number of unique incoming users
        weight_threshold: total transaction amount
        max_nodes: safety limit

    Returns:
        list of suspicious nodes
    """

    try:
        if graph is None or len(graph.nodes) == 0:
            return []

        if len(graph.nodes) > max_nodes:
            logging.warning("⚠️ Graph too large, skipping star detection")
            return []

        suspicious_nodes = []

        for node in graph.nodes():
            # -------------------------
            # Incoming degree
            # -------------------------
            incoming_degree = graph.in_degree(node)

            if incoming_degree < threshold:
                continue

            # -------------------------
            # Total incoming amount
            # -------------------------
            total_weight = 0

            for u, v, data in graph.in_edges(node, data=True):
                total_weight += data.get("weight", 1.0)

            # -------------------------
            # Decision
            # -------------------------
            if total_weight >= weight_threshold:
                suspicious_nodes.append(node)

        return suspicious_nodes

    except Exception as e:
        logging.error(f"❌ Star detection error: {e}")
        return []