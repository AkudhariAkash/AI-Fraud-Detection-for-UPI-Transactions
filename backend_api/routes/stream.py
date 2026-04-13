# backend-api/routes/stream.py

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
import asyncio
import json
import logging
import uuid

# ✅ FIXED imports
from ..services.kafka_service import create_consumer
from ..services.cache import add_transaction, add_alert

router = APIRouter()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


# -----------------------------
# Async Event Stream (SSE)
# -----------------------------
async def event_stream():
    txn_consumer = None
    alert_consumer = None
    try:
        # Use anonymous consumers for SSE to avoid consumer-group rebalances
        # when multiple dashboard tabs are opened.
        _stream_id = str(uuid.uuid4())[:8]
        logging.info(f"🚀 SSE stream starting ({_stream_id})")
        txn_consumer = create_consumer("graph_enriched_transactions", group_id=None)
        alert_consumer = create_consumer("fraud_alerts", group_id=None)

        logging.info(f"🚀 SSE stream started ({_stream_id})")

        while True:
            # -------------------------
            # Transactions
            # -------------------------
            txn_msgs = txn_consumer.poll(timeout_ms=100)

            for _, messages in txn_msgs.items():
                for msg in messages:
                    txn = msg.value

                    # ✅ use function
                    add_transaction(txn)

                    yield f"event: transaction\ndata: {json.dumps(txn)}\n\n"

            # -------------------------
            # Alerts
            # -------------------------
            alert_msgs = alert_consumer.poll(timeout_ms=100)

            for _, messages in alert_msgs.items():
                for msg in messages:
                    alert = msg.value

                    # ✅ use function
                    add_alert(alert)

                    yield f"event: alert\ndata: {json.dumps(alert)}\n\n"

            # heartbeat
            yield "event: heartbeat\ndata: {}\n\n"

            await asyncio.sleep(0.1)

    except Exception as e:
        logging.error(f"❌ SSE stream error: {e}")

        yield f"event: error\ndata: {json.dumps({'error': str(e)})}\n\n"
    finally:
        try:
            if txn_consumer is not None:
                txn_consumer.close()
        except Exception:
            pass
        try:
            if alert_consumer is not None:
                alert_consumer.close()
        except Exception:
            pass


# -----------------------------
# Route
# -----------------------------
@router.get("/stream")
async def stream():
    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream"
    )
