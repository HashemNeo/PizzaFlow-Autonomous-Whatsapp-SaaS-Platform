"""Stage 01: Intake - Classify intent and extract order basics.

Process: Call router (qwen3:8b) to determine intent, sentiment, urgency
Output: intent, sentiment, urgency, customer_context
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.moe.ollama_controller import RouterOutput, get_ollama_client

logger = logging.getLogger(__name__)


class IntakeResult(BaseModel):
    """Result from intake stage."""
    intent: str = Field(default="new_order", description="Order intent: new_order, voice, query")
    sentiment: str = Field(default="neutral", description="Customer sentiment: happy, neutral, angry, sad")
    urgency: str = Field(default="medium", description="Order urgency: low, medium, high")
    language: str = Field(default="en", description="Language code: en or other")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Classification confidence")
    customer_context: Dict[str, Any] = Field(default_factory=dict, description="Additional context")


async def classify_intent(
    text: str,
    customer_context: Optional[Dict[str, Any]] = None,
    ollama_client=None,
) -> IntakeResult:
    """Classify customer message intent using qwen3:8b.
    
    Args:
        text: Customer message text
        customer_context: Existing context from previous stages
        ollama_client: Optional Ollama client instance
        
    Returns:
        IntakeResult with classification
    """
    if ollama_client is None:
        ollama_client = get_ollama_client()
    
    prompt = f"""Classify the following customer message for a pizza order system.

Message: "{text}"
Customer context: {customer_context or {}}

Return a JSON with fields:
- intent: one of "new_order", "voice", "query", "complaint"
- sentiment: one of "happy", "neutral", "angry", "sad"
- urgency: one of "low", "medium", "high"
- language: "en" or "other"
- confidence: float 0-1

Example: {"intent": "new_order", "sentiment": "neutral", "urgency": "medium", "language": "en", "confidence": 0.95}"""
    
    try:
        result = await ollama_client.generate(
            model="qwen3:8b",
            prompt=prompt,
            system="You are a pizza order intent classifier.",
            format="json",
            temperature=0.3,
        )
        
        import json
        parsed = json.loads(result.get("response", "{}"))
        
        return IntakeResult(
            intent=parsed.get("intent", "new_order"),
            sentiment=parsed.get("sentiment", "neutral"),
            urgency=parsed.get("urgency", "medium"),
            language=parsed.get("language", "en"),
            confidence=parsed.get("confidence", 1.0),
            customer_context=customer_context or {},
        )
    except Exception as e:
        logger.error(f"Intent classification error: {e}")
        return IntakeResult()


async def handle_intake_stage(
    stage: str,
    text: str = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the intake stage.
    
    Processes text message through intent classifier.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get text from kwargs or other sources
    customer_text = text or kwargs.get("sample_text", "")
    
    # Get existing context
    existing_context = kwargs.get("customer_context", {})
    
    # Classify intent
    result = await classify_intent(customer_text, existing_context)
    
    # Prepare next stage data
    next_data = {
        "intent": result.intent,
        "sentiment": result.sentiment,
        "urgency": result.urgency,
        "language": result.language,
        "confidence": result.confidence,
    }
    
    # Update conversation state to extraction
    if orchestrator:
        await orchestrator._set_current_stage(wa_id, STAGE_EXTRACTION)
    
    return {
        "next_stage": STAGE_EXTRACTION,
        "intake_result": result,
        **next_data,
    }