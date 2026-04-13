# backend-api/routes/genai.py

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse
import logging
import uuid

# ✅ FIXED import
from ..services.genai_service import get_explanation

router = APIRouter()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)


@router.post("/explain")
async def explain(request: Request):
    request_id = str(uuid.uuid4())

    try:
        txn = await request.json()

        if not txn:
            raise HTTPException(status_code=400, detail="Invalid input")

        logging.info(f"[{request_id}] 📥 Explain request received")

        stream = get_explanation(txn)

        if stream is None:
            raise HTTPException(status_code=500, detail="GenAI service unavailable")

        logging.info(f"[{request_id}] 🧠 Streaming explanation started")

        return StreamingResponse(
            stream,
            media_type="text/plain"
        )

    except HTTPException as e:
        raise e

    except Exception as e:
        logging.error(f"[{request_id}] ❌ Explain API error: {e}")

        async def fallback():
            yield "Unable to generate explanation at the moment."

        return StreamingResponse(
            fallback(),
            media_type="text/plain"
        )