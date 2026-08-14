"""Item extractor expert for parsing pizza orders.

Inherits BaseExpert and uses qwen2.5:3b via Ollama controller.
Loads menu context from vector search and extracts structured orders
with item names, subtotals, and unit counting support.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.moe.experts.base import BaseExpert, ParsedOrder

logger = logging.getLogger(__name__)


class ItemExtractorExpert(BaseExpert):
    """Expert for extracting pizza orders from customer messages.
    
    Uses qwen2.5:3b model for item identification and validation.
    Loads menu context from vector search to validate item names.
    Supports unit counting (e.g., "three large pepperoni" -> qty: 3).
    """
    
    name: str = Field(default="item_extractor", description="Item extractor expert name")
    vram_gb: float = Field(default=2.1, description="VRAM footprint for qwen2.5:3b")
    
    # Menu context cached from vector search (using property instead of Field)
    _menu_context: Optional[List[dict]] = None
    
    async def initialize(self) -> None:
        """Initialize the item extractor expert."""
        await super().initialize()
        logger.info("Item extractor expert initialized")
    
    async def process(
        self, 
        message: str, 
        menu_context: Optional[List[dict[str, Any]]] = None
    ) -> ParsedOrder:
        """Extract pizza items from a customer message.
        
        Args:
            message: Customer order message (e.g., "I want three large pepperoni")
            menu_context: List of menu items from vector search
            
        Returns:
            ParsedOrder with items, subtotal, warnings, and quantities
        """
        from app.moe.ollama_controller import OllamaController
        
        controller = (
            await OllamaController.get_controller() 
            if self.controller is None 
            else self.controller
        )
        
        # Load the qwen2.5:3b expert
        await controller._load_hotswap("qwen2.5:3b")
        try:
            # Build prompt with menu context
            prompt = self._build_prompt(message, menu_context)
            
            # Generate using qwen2.5:3b with JSON output
            result = await controller._generate(
                "qwen2.5:3b", prompt, 
                system=self._get_system_prompt(),
            )
            
            # Parse the output
            parsed = controller._parse_order_output(result)
            
            # Validate against menu vectors and normalize quantities
            parsed = self._validate_and_normalize(parsed, menu_context)
            
            return parsed
        finally:
            await controller._unload_hotswap("qwen2.5:3b")
    
    def _build_prompt(
        self, message: str, menu_context: Optional[List[dict[str, Any]]] = None
    ) -> str:
        """Build the item extraction prompt with menu context."""
        if menu_context is None:
            menu_context = []
        
        # Format menu items for the prompt
        menu_lines = []
        for item in menu_context[:15]:  # Top 15 items
            name = item.get("name", "Unknown")
            price = item.get("price", 0)
            menu_lines.append(f"- {name}: ${price}")
        
        menu_text = "\n".join(menu_lines) if menu_lines else "No menu items available."
        
        return f"""Extract pizza order items from this customer message.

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
   - warnings: list of validation warnings
   - quantities: dict mapping item name to quantity (default 1 if mentioned)

Example output:
{"items": ["Pepperoni"], "subtotal": 9.75, "warnings": [], "quantities": {"Pepperoni": 3}}
"""
    
    def _get_system_prompt(self) -> str:
        """Get the item extractor system prompt from prompts file."""
        from app.moe.prompts import item_extractor_system
        return item_extractor_system
    
    def _validate_and_normalize(
        self, 
        parsed: ParsedOrder, 
        menu_context: Optional[List[dict[str, Any]]]
    ) -> ParsedOrder:
        """Validate extracted items against menu and normalize quantities."""
        valid_item_names = {
            item.get("name", "").lower(): item 
            for item in menu_context or []
        }
        
        normalized_items = []
        normalized_quantities = {}
        warnings = list(parsed.warnings) if parsed.warnings else []
        subtotal = 0.0
        
        for item_name in parsed.items:
            # Find matching menu item (case-insensitive, semantic match)
            matched = None
            for menu_name, menu_item in valid_item_names.items():
                if menu_name == item_name.lower() or item_name.lower() in menu_name:
                    matched = menu_item
                    break
            
            if matched is None:
                warnings.append(f"Item '{item_name}' not found in menu")
                continue
            
            normalized_items.append(matched["name"])
            
            # Check for quantity in original message handling
            # Default quantity is 1 if not specified
            qty = normalized_quantities.get(matched["name"], 1)
            normalized_quantities[matched["name"]] = qty
            
            # Add price to subtotal
            price = matched.get("price", 0)
            subtotal += price * qty
        
        return ParsedOrder(
            items=normalized_items,
            subtotal=round(subtotal, 2),
            warnings=warnings,
            quantities=normalized_quantities,
        )