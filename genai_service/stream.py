# genai-service/stream.py

import asyncio
import logging

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# Async Streaming Generator
# -----------------------------
async def stream_text(text, delay=0.01, chunk_size=20):
    """
    Async streaming generator for FastAPI

    Args:
        text (str): full response
        delay (float): delay between chunks
        chunk_size (int): characters per chunk
    """

    try:
        if not text:
            yield "No explanation available."
            return

        # -------------------------
        # Stream in chunks
        # -------------------------
        for i in range(0, len(text), chunk_size):
            chunk = text[i:i + chunk_size]

            yield chunk
            await asyncio.sleep(delay)

    except Exception as e:
        logging.error(f"❌ Streaming error: {e}")
        yield "\n[Streaming error occurred]"