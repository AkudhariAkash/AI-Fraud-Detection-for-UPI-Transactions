# graph-service/community.py

import networkx as nx
import logging

try:
    import community as community_louvain
except ImportError:
    community_louvain = None

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# -----------------------------
# Detect Communities (Louvain)
# -----------------------------
def detect_communities(graph, use_weights=True, max_nodes=5000):
    """
    Detect communities using Louvain clustering.

    Args:
        graph: NetworkX graph
        use_weights: whether to use edge weights
        max_nodes: limit to avoid heavy computation

    Returns:
        dict {node: community_id}
    """

    try:
        # -------------------------
        # Safety checks
        # -------------------------
        if graph is None or len(graph.nodes) == 0:
            return {}

        if community_louvain is None:
            logging.warning("⚠️ community-louvain not installed")
            return {}

        # -------------------------
        # Limit graph size (important)
        # -------------------------
        if len(graph.nodes) > max_nodes:
            logging.warning(f"⚠️ Graph too large ({len(graph.nodes)} nodes), skipping community detection")
            return {}

        # -------------------------
        # Convert to undirected
        # -------------------------
        undirected = graph.to_undirected()

        # -------------------------
        # Add default weights if missing
        # -------------------------
        if use_weights:
            for u, v in undirected.edges():
                if "weight" not in undirected[u][v]:
                    undirected[u][v]["weight"] = 1.0

        # -------------------------
        # Run Louvain
        # -------------------------
        partition = community_louvain.best_partition(
            undirected,
            weight="weight" if use_weights else None
        )

        return partition

    except Exception as e:
        logging.error(f"❌ Community detection error: {e}")
        return {}