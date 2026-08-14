"""Stage 05: Fulfillment - Create DB record, push to kitchen, start tracking.

Process: Create order record in DB, push to kitchen display system,
         start GPS tracking, generate tracking ID
Output: order_id, tracking_id, kitchen_status
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class FulfillmentResult(BaseModel):
    """Result from fulfillment stage."""
    order_id: str = Field(default="", description="Database order ID")
    tracking_id: str = Field(default="", description="Customer tracking ID")
    kitchen_status: str = Field(default="preparing", description="Kitchen order status")
    dispatch_status: str = Field(default="pending", description="Dispatch status")
    estimated_delivery: str = Field(default="", description="Estimated delivery time string")
    start_time: str = Field(default="", description="Order start timestamp")
    branch_id: str = Field(default="", description="Allocated branch ID")


async def create_order_record(
    items: list[str],
    subtotal: float,
    branch_id: str,
    delivery_lat: float,
    delivery_lon: float,
    customer_wa_id: str,
    special_instructions: str = "",
) -> FulfillmentResult:
    """Create order record in database and push to kitchen.
    
    In production, this would:
    1. Insert order into PostgreSQL/SQLite database
    2. Push to kitchen display system via WebSocket/REST
    3. Start GPS tracking for delivery
    
    Args:
        items: List of ordered items
        subtotal: Order subtotal
        branch_id: Allocated branch ID
        delivery_lat: Delivery latitude
        delivery_lon: Delivery longitude
        customer_wa_id: Customer WhatsApp ID
        special_instructions: Any special instructions
        
    Returns:
        FulfillmentResult with order and tracking IDs
    """
    order_id = str(uuid.uuid4())
    tracking_id = f"track_{order_id}"
    start_time = datetime.now(timezone.utc).isoformat()
    
    # Calculate estimated delivery
    eta_minutes = 30  # base ETA
    estimated_delivery = (
        datetime.now(timezone.utc)
        .replace(tzinfo=None)
        .replace(hour=(datetime.now(timezone.utc).hour + eta_minutes // 60) % 24,
                minute=(datetime.now(timezone.utc).minute + eta_minutes % 60) % 60)
        .isoformat()
    )
    
    # TODO: In production, insert into DB:
    # INSERT INTO orders (id, wa_id, branch_id, items, subtotal, status, created_at)
    # VALUES (?, ?, ?, ?, ?, 'preparing', ?)
    
    # TODO: Push to kitchen display system
    # e.g., ws_send(kitchen_channel, {order_id, items, status: preparing})
    
    # TODO: Start GPS tracking
    # e.g., start_tracking(tracking_id, branch_lat, branch_lon)
    
    logger.info(
        f"Order created: {order_id}, branch: {branch_id}, "
        f"items: {items}, subtotal: {subtotal}"
    )
    
    return FulfillmentResult(
        order_id=order_id,
        tracking_id=tracking_id,
        kitchen_status="preparing",
        dispatch_status="pending",
        estimated_delivery=estimated_delivery,
        start_time=start_time,
        branch_id=branch_id,
    )


async def handle_fulfillment_stage(
    stage: str,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the fulfillment stage.
    
    Creates order record, pushes to kitchen, starts tracking.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get order data from previous stages
    items = kwargs.get("items", [])
    subtotal = kwargs.get("subtotal", 0.0)
    branch_id = kwargs.get("branch_id", "")
    delivery_lat = kwargs.get("delivery_lat", 0.0)
    delivery_lon = kwargs.get("delivery_lon", 0.0)
    
    # Create order record
    result = await create_order_record(
        items=items,
        subtotal=subtotal,
        branch_id=branch_id,
        delivery_lat=delivery_lat,
        delivery_lon=delivery_lon,
        customer_wa_id=wa_id,
    )
    
    # Update conversation state to post-delivery
    if orchestrator:
        await orchestrator._set_current_stage(wa_id, STAGE_POST_DELIVERY)
    
    return {
        "next_stage": STAGE_POST_DELIVERY,
        "fulfillment_result": result,
        "order_id": result.order_id,
        "tracking_id": result.tracking_id,
    }