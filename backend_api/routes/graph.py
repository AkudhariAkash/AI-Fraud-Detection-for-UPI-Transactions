from fastapi import APIRouter, Query
import logging

from ..services.db_service import fetch_network_graph

router = APIRouter()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")


@router.get("/graph/network")
def graph_network(limit: int = Query(default=600, ge=50, le=2000)):
    try:
        return fetch_network_graph(limit=limit)
    except Exception as exc:
        logging.error(f"Graph network error: {exc}")
        return {"window_minutes": 30, "nodes": [], "edges": []}
