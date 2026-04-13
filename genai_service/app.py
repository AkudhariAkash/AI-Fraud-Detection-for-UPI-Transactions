# genai-service/app.py

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse
import logging
import asyncio



try:
    from .gemini_client import generate_response
    from .prompt_builder import build_prompt
    from .stream import stream_text
except ImportError:
    # Fallback for module execution as top-level script in Docker.
    from gemini_client import generate_response
    from prompt_builder import build_prompt
    from stream import stream_text

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

app = FastAPI()


# -----------------------------
# Health Check
# -----------------------------
@app.get("/health")
def health():
    return {"status": "ok"}


# -----------------------------
# Explain Endpoint
# -----------------------------
@app.post("/explain")
async def explain(request: Request):
    try:
        txn = await request.json()

        if not txn:
            raise HTTPException(status_code=400, detail="Invalid input")

        # -------------------------
        # Build Prompt
        # -------------------------
        prompt = build_prompt(txn)

        # -------------------------
        # Call LLM (async wrapper)
        # -------------------------
        loop = asyncio.get_event_loop()

        response_text = await loop.run_in_executor(
            None,
            generate_response,
            prompt
        )

        logging.info("✅ Explanation generated")

        # -------------------------
        # Stream response
        # -------------------------
        return StreamingResponse(
            stream_text(response_text),
            media_type="text/plain"
        )

    except HTTPException as e:
        raise e

    except Exception as e:
        logging.error(f"❌ GenAI error: {e}")

        # fallback response
        fallback = "Unable to generate explanation at the moment."

        return StreamingResponse(
            stream_text(fallback),
            media_type="text/plain"
        )
