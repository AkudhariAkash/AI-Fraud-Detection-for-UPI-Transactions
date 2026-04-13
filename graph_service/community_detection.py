import logging
import networkx as nx

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


def detect_communities(graph, use_weights=True, max_nodes=5000):
    try:
        if graph is None or len(graph.nodes) == 0:
            return {}

        louvain_fn = getattr(nx.community, "louvain_communities", None)
        if louvain_fn is None:
            logging.warning("⚠️ networkx louvain_communities unavailable")
            return {}

        if len(graph.nodes) > max_nodes:
            logging.warning(f"⚠️ Graph too large ({len(graph.nodes)} nodes), skipping community detection")
            return {}

        undirected = graph.to_undirected()

        if use_weights:
            for u, v in undirected.edges():
                if "weight" not in undirected[u][v]:
                    undirected[u][v]["weight"] = 1.0

        communities = louvain_fn(
            undirected,
            weight="weight" if use_weights else None,
            seed=42,
        )
        partition = {}
        for idx, members in enumerate(communities):
            for node in members:
                partition[node] = idx
        return partition

    except Exception as exc:
        logging.error(f"❌ Community detection error: {exc}")
        return {}
