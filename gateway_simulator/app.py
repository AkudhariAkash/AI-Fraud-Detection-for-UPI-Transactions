# gateway-simulator/app.py

from fastapi import FastAPI, Request
import logging
import uuid
import time

# ✅ Use RELATIVE IMPORTS (fix for your issue)
from .routes.hold import router as hold_router
from .routes.block import router as block_router
from .routes.release import router as release_router
from .routes.status import router as status_router

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# App Init
# -----------------------------
app = FastAPI(
    title="Payment Gateway Simulator",
    version="1.0.0",
    description="Simulates hold, block, release, and status APIs for fraud system"
)

# -----------------------------
# Middleware (Request Tracking)
# -----------------------------
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start_time = time.time()

    logging.info(f"[{request_id}] ➡️ {request.method} {request.url}")

    response = await call_next(request)

    duration = round(time.time() - start_time, 3)
    logging.info(f"[{request_id}] ⬅️ {response.status_code} ({duration}s)")

    return response


# -----------------------------
# Routers with Prefix + Tags
# -----------------------------
app.include_router(hold_router, prefix="/api/v1", tags=["HOLD"])
app.include_router(block_router, prefix="/api/v1", tags=["BLOCK"])
app.include_router(release_router, prefix="/api/v1", tags=["RELEASE"])
app.include_router(status_router, prefix="/api/v1", tags=["STATUS"])


# -----------------------------
# Health Check
# -----------------------------
@app.get("/health")
def health():
    return {"status": "ok"}


# -----------------------------
# Root
# -----------------------------
@app.get("/")
def root():
    return {
        "message": "🚀 Gateway Simulator Running",
        "version": "1.0.0"
    }