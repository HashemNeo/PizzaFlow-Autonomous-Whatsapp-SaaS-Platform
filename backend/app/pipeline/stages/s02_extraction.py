"""Stage 02: Extraction - Extract order items and validate.

Process: Call item extractor (qwen2.5:3b) with menu context
Output: parsed order with items, subtotal, quantities, warnings
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.moe.ollama_controller import OrderOutput, get_ollama_client
from app.vector_ingestion.ingest_menu import search_menu

logger = logging.getLogger(__name__)


class ExtractionResult(BaseModel):
    """Result from extraction stage."""
    items: list[str] = Field(default_factory=list, description="Ordered item names")
    subtotal: float = Field(default=0.0, description="Order subtotal in USD")
    warnings: list[str] = Field(default_factory=list, description="Validation warnings")
    quantities: dict[str, int] = Field(default_factory=dict, description="Item name -> quantity mapping")
    menu_items_matched: int = Field(default=0, description="Count of menu items matched")


async def extract_items(
    message: str,
    menu_context: Optional[list[dict]] = None,
    ollama_client=None,
) -> ExtractionResult:
    """Extract pizza order items using qwen2.5:3b with menu context.
    
    Args:
        message: Customer order message
        menu_context: Menu items from vector search
        ollama_client: Optional Ollama client instance
        
    Returns:
        ExtractionResult with parsed order
    """
    if ollama_client is None:
        ollama_client = get_ollama_client()
    
    # If no menu context provided, search vector DB
    if menu_context is None:
        # This would require a store_id - using default for now
        # In production, this would search the user's store menu
        menu_context = []  # Placeholder
    
    # Build prompt with menu context
    menu_text = "\n".join([
        f"- {item.get('name', 'Unknown')} (${item.get('price', '?')})" 
        for item in menu_context[:15]
    ]) if menu_text else "No menu items available."
    
    prompt = f"""Extract pizza order items from this customer message.

Customer message: "{message}"
Available menu items:
{menu_text}

Instructions:
1. Identify only items that exactly match or semantically match the menu items above
2. Handle unit counting: "three large pepperoni" -> quantity: 3, item: "Pepperoni"
3. "large" or "small" before item names indicate size, not separate items
4. "extra" toppings are additional items if not already included
5. Return JSON with fields:
   - items: list of item names (from menu above only)
   - subtotal: float total price
   - warnings: list of validation warnings (e.g., "item not found", "invalid quantity")
   - quantities: dict mapping item name to quantity (default 1 if mentioned)

Example output:
{"items": ["Pepperoni"], "subtotal": 9.75, "warnings": [], "quantities": {"Pepperoni": 3}}"""
    
    try:
        result = await ollama_client.generate(
            model="qwen2.5:3b",
            prompt=prompt,
            system="You are a pizza order item extractor.",
            format="json",
            temperature=0.3,
        )
        
        import json
        parsed = json.loads(result.get("response", "{}"))
        
        # Validate against menu vectors
        validated = await _validate_items(parsed, menu_context)
        
        return ExtractionResult(
            items=validated.get("items", []),
            subtotal=validated.get("subtotal", 0.0),
            warnings=validated.get("warnings", []),
            quantities=validated.get("quantities", {}),
            menu_items_matched=len(validated.get("items", [])),
        )
    except Exception as e:
        logger.error(f"Item extraction error: {e}")
        return ExtractionResult()


async def _validate_items(
    parsed: dict,
    menu_context: list[dict],
) -> dict:
    """Validate extracted items against menu vectors."""
    if not menu_context:
        return parsed
    
    valid_item_names = {
        item.get("name", "").lower(): item 
        for item in menu_context
    }
    
    normalized_items = []
    normalized_quantities = {}
    warnings = list(parsed.get("warnings", []))
    subtotal = 0.0
    
    for item_name in parsed.get("items", []):
        matched = None
        for menu_name, menu_item in valid_item_names.items():
            if menu_name == item_name.lower() or item_name.lower() in menu_name:
                matched = menu_item
                break
        
        if matched is None:
            warnings.append(f"Item '{item_name}' not found in menu")
            continue
        
        normalized_items.append(matched["name"])
        
        qty = normalized_quantities.get(matched["name"], 1)
        normalized_quantities[matched["name"]] = qty
        
        price = matched.get("price", 0)
        subtotal += price * qty
    
    return {
        "items": normalized_items,
        "subtotal": round(subtotal, 2),
        "warnings": warnings,
        "quantities": normalized_quantities,
    }


async def handle_extraction_stage(
    stage: str,
    cleaned_text: str = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the extraction stage.
    
    Extracts order items from cleaned transcript or text.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get message to extract from
    message = cleaned_text or kwargs.get("sample_text", "")
    
    # Get menu context from previous stages or vector search
    menu_context = kwargs.get("menu_context", [])
    if not menu_context:
        # TODO: Fetch from vector DB using store_id
        pass
    
    # Extract items
    result = await extract_items(message, menu_context)
    
    # Prepare next stage data
    next_data = {
        "items": result.items,
        "subtotal": result.subtotal,
        "warnings": result.warnings,
        "quantities": result.quantities,
    }
    
    # Update conversation state to routing
    if orchestrator:
        await orchestrator._set_current_stage(wa_id, STAGE_ROUTING)
    
    return {
        "next_stage": STAGE_ROUTING,
        "extraction_result": result,
        **next_data,
    }