"""Stage 04: Confirmation - Generate confirmation and await customer reply.

Process: Generate order confirmation message, send to customer,
         await reply, transition based on confirmation
Output: confirmation_message, needs_confirmation flag
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ConfirmationResult(BaseModel):
    """Result from confirmation stage."""
    confirmation_message: str = Field(default="", description="Order confirmation message")
    needs_confirmation: bool = Field(default=True, description="Whether awaiting customer reply")
    order_summary: Dict[str, Any] = Field(default_factory=dict, description="Order summary details")
    confirmation_id: str = Field(default="", description="Unique confirmation ID")
    customer_reply: Optional[str] = Field(default=None, description="Customer reply if received")


async def generate_confirmation(
    items: list[str],
    subtotal: float,
    branch_id: str,
    eta_minutes: int,
    special_instructions: str = "",
) -> ConfirmationResult:
    """Generate order confirmation message.
    
    Args:
        items: List of ordered items
        subtotal: Order subtotal
        branch_id: Allocated branch
        eta_minutes: Estimated delivery time
        special_instructions: Any special instructions
        
    Returns:
        ConfirmationResult with message and state
    """
    item_list = ", ".join(items) if items else "items"
    
    confirmation_message = f"""🍕 Your Pizza Order Confirmation

Order Summary:
• {item_list}
• Subtotal: ${subtotal:.2f}
• Branch: {branch_id}
• Estimated delivery: {eta_minutes} minutes

Please reply:
• "Confirm" to accept
• "Modify" to change items
• "Cancel" to cancel order

Thank you!"""

    confirmation_id = f"conf_{branch_id}_{int(asyncio.get_event_loop().time())}"

    return ConfirmationResult(
        confirmation_message=confirmation_message,
        needs_confirmation=True,
        order_summary={
            "items": items,
            "subtotal": subtotal,
            "branch_id": branch_id,
            "eta_minutes": eta_minutes,
        },
        confirmation_id=confirmation_id,
    )


async def handle_confirmation_stage(
    stage: str,
    customer_reply: str = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the confirmation stage.
    
    Processes customer reply to confirmation.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get order summary from kwargs
    order_summary = kwargs.get("order_summary", {})
    
    # Process customer reply
    reply = customer_reply or kwargs.get("sample_text", "")
    
    if reply:
        reply_lower = reply.strip().lower()
        
        if reply_lower in ["confirm", "y", "yes"]:
            # Customer confirmed - move to fulfillment
            logger.info(f"Customer confirmed order for {wa_id}")
            next_stage = STAGE_FULFILLMENT
            
            return {
                "next_stage": next_stage,
                "confirmation_result": {
                    "confirmation_message": "Order confirmed! 🎉",
                    "needs_confirmation": False,
                    "order_summary": order_summary,
                },
                "customer_confirmed": True,
            }
        elif reply_lower in ["modify", "change"]:
            # Customer wants to modify - go back to extraction
            logger.info(f"Customer wants to modify order for {wa_id}")
            next_stage = STAGE_EXTRACTION
            
            return {
                "next_stage": next_stage,
                "confirmation_result": {
                    "confirmation_message": "Please tell us what you'd like to modify:",
                    "needs_confirmation": False,
                },
                "customer_wants_modify": True,
            }
        elif reply_lower in ["cancel", "c", "no"]:
            # Customer cancelled
            logger.info(f"Customer cancelled order for {wa_id}")
            next_stage = STAGE_POST_DELIVERY  # End pipeline
            
            # Mark order as cancelled in Redis
            if orchestrator:
                await orchestrator._abandon_cart(wa_id)
            
            return {
                "next_stage": next_stage,
                "confirmation_result": {
                    "confirmation_message": "Order cancelled. We're here if you need anything else! 👋",
                    "needs_confirmation": False,
                },
                "customer_cancelled": True,
            }
        else:
            # Unclear reply - ask again
            logger.info(f"Unclear reply from {wa_id}: {reply}")
            return {
                "next_stage": STAGE_CONFIRMATION,
                "confirmation_result": {
                    "confirmation_message": "Please reply with 'Confirm', 'Modify', or 'Cancel':",
                    "needs_confirmation": True,
                },
            }
    
    # Still awaiting confirmation
    return {
        "next_stage": STAGE_CONFIRMATION,
        "confirmation_result": {
            "confirmation_message": kwargs.get("confirmation_message", ""),
            "needs_confirmation": True,
        },
    }