"""Socket.IO real-time event service for the admin panel.

Provides a Socket.IO server instance and helpers to emit order
updates to connected admin clients.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

import socketio

logger = logging.getLogger(__name__)

# Create the Socket.IO server (async mode, works with FastAPI/ASGI)
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)

# Wrap as ASGI app for mounting in FastAPI
socket_app = socketio.ASGIApp(sio)


# ----------------------------------------------------------------------
# Connection handlers
# ----------------------------------------------------------------------
@sio.event
async def connect(sid: str, environ: dict, auth: Optional[dict] = None) -> bool:
    """Handle client connection."""
    logger.info("Socket client connected: %s", sid)
    # Join the admin room
    await sio.enter_room(sid, "admin")
    return True


@sio.event
async def disconnect(sid: str) -> None:
    """Handle client disconnection."""
    logger.info("Socket client disconnected: %s", sid)
    await sio.leave_room(sid, "admin")


@sio.event
async def join_admin(sid: str, data: Optional[dict] = None) -> None:
    """Client requests to join the admin room."""
    await sio.enter_room(sid, "admin")
    await sio.emit("joined_admin", {"status": "ok"}, to=sid)


# ----------------------------------------------------------------------
# Emit helpers
# ----------------------------------------------------------------------
async def emit_order_update(order_data: dict[str, Any]) -> None:
    """Emit a new/updated order event to all admin clients."""
    await sio.emit("order_update", order_data, room="admin")


async def emit_kitchen_update(kitchen_data: dict[str, Any]) -> None:
    """Emit a kitchen status update to all admin clients."""
    await sio.emit("kitchen_update", kitchen_data, room="admin")


async def emit_driver_update(driver_data: dict[str, Any]) -> None:
    """Emit a driver status update to all admin clients."""
    await sio.emit("driver_update", driver_data, room="admin")


async def emit_ai_update(ai_data: dict[str, Any]) -> None:
    """Emit an AI/VRAM status update to all admin clients."""
    await sio.emit("ai_update", ai_data, room="admin")


# ----------------------------------------------------------------------
# Background task: simulate real-time order feed
# ----------------------------------------------------------------------
async def order_feed_loop() -> None:
    """Background task that periodically emits sample order updates.

    In production this would be triggered by actual order events from
    the pipeline. For the demo, it emits a sample order every 10 seconds.
    """
    import time

    sample_orders = [
        {
            "order_id": "ord_1024",
            "customer": "Youssef T.",
            "items": ["Pepperoni Pizza", "Garlic Bread"],
            "total": 26.99,
            "status": "preparing",
            "branch_id": "main",
            "timestamp": time.time(),
        },
        {
            "order_id": "ord_1025",
            "customer": "Nour E.",
            "items": ["Quattro Formaggi", "Caesar Salad"],
            "total": 24.99,
            "status": "confirmed",
            "branch_id": "north",
            "timestamp": time.time(),
        },
        {
            "order_id": "ord_1026",
            "customer": "Karim S.",
            "items": ["BBQ Chicken", "Wings"],
            "total": 29.50,
            "status": "out_for_delivery",
            "branch_id": "west",
            "timestamp": time.time(),
        },
    ]

    idx = 0
    while True:
        await asyncio.sleep(10)
        
        # Emit order update
        order = sample_orders[idx % len(sample_orders)]
        order["timestamp"] = time.time()
        await emit_order_update(order)
        
        # Emit KPI/AI update every 20 seconds
        if idx % 2 == 0:
            import random
            from app.core.config import get_settings
            settings = get_settings()
            
            # Simulate shifting KPIs
            await emit_ai_update({
                "revenue_today": 1247.50 + random.uniform(0, 100),
                "active_orders": 8 + random.randint(-2, 5),
                "csat_score": round(4.6 + random.uniform(-0.1, 0.2), 1),
                "vram_usage_percent": random.randint(40, 85),
                "timestamp": time.time()
            })
            
        idx += 1
