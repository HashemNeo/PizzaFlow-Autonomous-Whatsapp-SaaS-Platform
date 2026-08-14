"""MoE intent router - classifies customer messages and routes to experts.

Uses qwen3:8b as the permanent router model, with hot-swap experts
for item extraction (qwen2.5:3b) and voice parsing (qwen2.5:1.5b).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.core.ollama_client import get_ollama_client
from app.moe.ollama_controller import OllamaController

logger = logging.getLogger(__name__)


# Global controller instance
_controller: OllamaController | None = None
_controller_lock = asyncio.Lock()


async def get_controller() -> OllamaController:
    """Get or create the global OllamaController instance."""
    global _controller
    if _controller is None:
        async with _controller_lock:
            if _controller is None:
                _controller = OllamaController()
    return _controller


class RouterOutput(BaseModel):
    """Output from the MoE intent router."""
    intent: str = Field(description="Classified intent: new_order, voice, query, etc.")
    confidence: float = Field(
        default=1.0, ge=0.0, le=1.0,
        description="Classification confidence (0-1)"
    )
    required_expert: str | None = Field(
        default=None,
        description="Expert model to trigger (qwen2.5:3b or qwen2.5:1.5b)",
    )
    human_handoff: bool = Field(
        default=False,
        description="Whether to trigger human handoff (e.g., angry sentiment)",
    )


async def intent_router(
    message: str,
    customer_context: dict[str, Any] | None = None,
    top_vector_results: list[dict[str, Any]] | None = None,
) -> RouterOutput:
    """Route a customer message using the MoE router.
    
    Classification logic:
    - If intent == "new_order" -> trigger qwen2.5:3b item extractor
    - If message_type == "voice" -> trigger qwen2.5:1.5b voice parser first
    - If sentiment == "angry" -> trigger human_handoff flag
    
    Args:
        message: Customer message text
        customer_context: Optional customer context (previous orders, etc.)
        top_vector_results: Top 5 vector search results from menu/history
    
    Returns:
        RouterOutput with intent, confidence, and required_expert
    """
    controller = await get_controller()
    ctx = customer_context or {}
    
    # Add vector search results to context if available
    if top_vector_results:
        ctx["vector_history"] = top_vector_results[:5]
    
    # Route using qwen3:8b
    result = await controller.route(message, ctx)
    
    # Apply routing rules
    # If message is voice type, trigger voice parser first
    if ctx.get("message_type") == "voice":
        result.required_expert = "qwen2.5:1.5b"
        result.intent = "voice"
    
    # If intent is new_order, trigger item extractor
    if result.intent == "new_order":
        result.required_expert = "qwen2.5:3b"
    
    # If sentiment is angry, trigger human handoff
    if result.intent == "query" or result.intent == "new_order":
        # Check for angry sentiment in the result
        if hasattr(result, 'sentiment') and result.sentiment == "angry":
            result.human_handoff = True
    
    logger.info(
        "Routed message intent=%s expert=%s handoff=%s",
        result.intent, result.required_expert, result.human_handoff,
    )
    
    return result