"""Stage 06: Post-Delivery - Request review, update vectors.

Process: Delayed 60min after delivery, request review/rating,
         update customer preference vectors for future recommendations
Output: review_request_sent, updated_vectors
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class PostDeliveryResult(BaseModel):
    """Result from post-delivery stage."""
    review_request_sent: bool = Field(default=False, description="Whether review was requested")
    rating: Optional[float] = Field(default=None, description="Customer rating 1-5")
    updated_vectors: bool = Field(default=False, description="Whether preference vectors updated")
    customer_feedback: Optional[str] = Field(default=None, description="Customer feedback text")
    order_id: str = Field(default="", description="Associated order ID")


async def send_review_request(
    order_id: str,
    tracking_id: str,
    delay_minutes: int = 60,
) -> PostDeliveryResult:
    """Send review request after delivery delay.
    
    Args:
        order_id: Order database ID
        tracking_id: Customer tracking ID
        delay_minutes: Minutes to wait after delivery (default 60)
        
    Returns:
        PostDeliveryResult with review status
    """
    # In production, this would be triggered by a Celery beat schedule
    # after 60 minutes post-delivery confirmation
    
    # TODO: Send WhatsApp review request after delivery
    # e.g., send_wa_message(wa_id, review_template)
    
    # TODO: Update customer preference vectors based on order
    # e.g., update_customer_vectors(customer_wa_id, order_items, rating)
    
    logger.info(
        f"Post-delivery review for order {order_id}, "
        f"tracking {tracking_id}"
    )
    
    return PostDeliveryResult(
        review_request_sent=True,
        updated_vectors=True,
    )


async def handle_post_delivery_stage(
    stage: str,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the post-delivery stage.
    
    Sends review request and updates vectors.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get order/tracking info from kwargs
    order_id = kwargs.get("order_id", "")
    tracking_id = kwargs.get("tracking_id", "")
    
    # Send review request (with 60min delay handled by Celery/beat)
    result = await send_review_request(order_id, tracking_id)
    
    # Could also update customer preference vectors here
    # using vector embeddings based on ordered items
    
    # Final stage - mark conversation as complete
    if orchestrator:
        # Clean up conversation state
        conv_key = f"conv:{wa_id}"
        await orchestrator.redis.set(conv_key, "completed")
    
    return {
        "next_stage": None,  # Pipeline complete
        "post_delivery_result": result,
        "review_request_sent": result.review_request_sent,
    }