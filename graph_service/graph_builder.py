# graph-service/graph_builder.py

import networkx as nx
import logging
import time
from collections import defaultdict

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


class TransactionGraph:
    def __init__(self, max_nodes=10000, ttl=3600):
        """
        Args:
            max_nodes: limit graph size
            ttl: time-to-live for edges (seconds)
        """
        self.graph = nx.DiGraph()
        self.max_nodes = max_nodes
        self.ttl = ttl

        # Track timestamps for pruning
        self.edge_times = {}

    # -----------------------------
    # Add Transaction
    # -----------------------------
    def add_transaction(self, sender, receiver, amount, timestamp=None):
        try:
            if not sender or not receiver:
                return

            timestamp = timestamp or time.time()

            # -------------------------
            # Aggregate edges
            # -------------------------
            if self.graph.has_edge(sender, receiver):
                self.graph[sender][receiver]["weight"] += amount
                self.graph[sender][receiver]["count"] += 1
                self.graph[sender][receiver]["last_txn"] = timestamp
            else:
                self.graph.add_edge(
                    sender,
                    receiver,
                    weight=amount,
                    count=1,
                    first_txn=timestamp,
                    last_txn=timestamp
                )

            # Track edge time
            self.edge_times[(sender, receiver)] = timestamp

            # -------------------------
            # Prune old edges
            # -------------------------
            self._prune_old_edges()

            # -------------------------
            # Limit graph size
            # -------------------------
            self._limit_graph_size()

        except Exception as e:
            logging.error(f"❌ Graph add error: {e}")

    # -----------------------------
    # Prune Old Edges
    # -----------------------------
    def _prune_old_edges(self):
        try:
            current_time = time.time()
            to_remove = []

            for (u, v), ts in self.edge_times.items():
                if current_time - ts > self.ttl:
                    to_remove.append((u, v))

            for u, v in to_remove:
                if self.graph.has_edge(u, v):
                    self.graph.remove_edge(u, v)
                self.edge_times.pop((u, v), None)

        except Exception as e:
            logging.error(f"❌ Pruning error: {e}")

    # -----------------------------
    # Limit Graph Size
    # -----------------------------
    def _limit_graph_size(self):
        try:
            if len(self.graph.nodes) <= self.max_nodes:
                return

            # Remove lowest-degree nodes first
            degrees = dict(self.graph.degree())
            sorted_nodes = sorted(degrees.items(), key=lambda x: x[1])

            remove_count = len(self.graph.nodes) - self.max_nodes

            for i in range(remove_count):
                node = sorted_nodes[i][0]
                self.graph.remove_node(node)

        except Exception as e:
            logging.error(f"❌ Graph size control error: {e}")

    # -----------------------------
    # Get Graph
    # -----------------------------
    def get_graph(self):
        return self.graph