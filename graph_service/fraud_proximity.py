# graph-service/fraud_proximity.py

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
# Fraud Distance (Optimized BFS)
# -----------------------------
def fraud_distance(graph, node, fraud_nodes, max_depth=4):
    """
    Compute minimum distance to any known fraud node.

    Args:
        graph: NetworkX graph
        node: current node
        fraud_nodes: set of known fraud nodes
        max_depth: limit search depth (performance)

    Returns:
        int distance or -1 if not reachable
    """

    try:
        if node not in graph or not fraud_nodes:
            return -1

        # -------------------------
        # BFS from node (fast)
        # -------------------------
        visited = set([node])
        queue = [(node, 0)]

        while queue:
            current, depth = queue.pop(0)

            # Stop if beyond depth
            if depth > max_depth:
                break

            # Found fraud node
            if current in fraud_nodes and current != node:
                return depth

            # Traverse neighbors
            for neighbor in graph.successors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, depth + 1))

        return -1

    except Exception as e:
        logging.error(f"❌ Fraud proximity error: {e}")
        return -1