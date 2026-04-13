# graph-service/pagerank.py

import networkx as nx
import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# -----------------------------
# Compute PageRank
# -----------------------------
def compute_pagerank(
    graph,
    alpha=0.85,
    max_iter=50,
    tol=1e-4,
    use_weights=True,
    max_nodes=5000
):
    """
    Compute PageRank scores for fraud importance.

    Args:
        graph: NetworkX graph
        alpha: damping factor
        max_iter: iterations (limit for speed)
        tol: convergence tolerance
        use_weights: use transaction weights
        max_nodes: safety limit

    Returns:
        dict {node: score}
    """

    try:
        # -------------------------
        # Safety checks
        # -------------------------
        if graph is None or len(graph.nodes) == 0:
            return {}

        if len(graph.nodes) > max_nodes:
            logging.warning(f"⚠️ Graph too large ({len(graph.nodes)} nodes), skipping PageRank")
            return {}

        # -------------------------
        # Ensure weights exist
        # -------------------------
        if use_weights:
            for u, v in graph.edges():
                if "weight" not in graph[u][v]:
                    graph[u][v]["weight"] = 1.0

        # -------------------------
        # Compute PageRank
        # -------------------------
        pr = nx.pagerank(
            graph,
            alpha=alpha,
            max_iter=max_iter,
            tol=tol,
            weight="weight" if use_weights else None
        )

        return pr

    except Exception as e:
        logging.error(f"❌ PageRank error: {e}")
        return {}