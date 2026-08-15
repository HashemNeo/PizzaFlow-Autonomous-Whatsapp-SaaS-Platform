"""FastAPI application entry point for Pizza Flow.

Mounts the WhatsApp webhook and admin API routers, plus the
Socket.IO server for real-time admin updates.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import admin, whatsapp
from app.db.session import init_db
from app.services.socket_service import order_feed_loop, socket_app

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    # Initialize database
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.warning("Database init failed: %s", e)

    # Start the real-time order feed background task
    feed_task = asyncio.create_task(order_feed_loop())
    logger.info("Order feed background task started")

    yield

    # Shutdown
    feed_task.cancel()
    try:
        await feed_task
    except asyncio.CancelledError:
        pass
    logger.info("Shutdown complete")


app = FastAPI(
    title="Pizza Flow API",
    description="AI-native WhatsApp Business automation for pizza delivery",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS for the Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict to your frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the Socket.IO ASGI app
app.mount("/socket.io", socket_app)

# Include API routers
app.include_router(whatsapp.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "service": "pizza-flow-backend"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)