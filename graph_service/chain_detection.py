# graph-service/chain_detection.py

import logging
import time

# -----------------------------
# Detect Transaction Chains
# -----------------------------
def detect_chain(graph, start_node, depth=4, time_window=600, max_chains=50):
    """
    Detect transaction chains starting from a node.

    Args:
        graph: directed graph (NetworkX)
        start_node: starting node
        depth: max chain length
        time_window: seconds (recent transactions)
        max_chains: limit results (performance safety)

    Returns:
        list of chains
    """

    chains = []
    current_time = time.time()

    try:
        if start_node not in graph:
            return []

        # -------------------------
        # DFS Traversal
        # -------------------------
        def dfs(node, path):
            # Stop if too many chains (safety)
            if len(chains) >= max_chains:
                return

            # Stop if depth reached
            if len(path) >= depth:
                chains.append(path)
                return

            # Traverse neighbors
            for neighbor in graph.successors(node):
                if neighbor in path:
                    continue  # avoid cycles

                # -------------------------
                # Time filtering
                # -------------------------
                edge_data = graph.get_edge_data(node, neighbor)

                if edge_data:
                    txn_time = edge_data.get("timestamp", current_time)

                    # Skip old transactions
                    if current_time - txn_time > time_window:
                        continue

                dfs(neighbor, path + [neighbor])

        dfs(start_node, [start_node])

        return chains

    except Exception as e:
        logging.error(f"❌ Chain detection error: {e}")
        return []