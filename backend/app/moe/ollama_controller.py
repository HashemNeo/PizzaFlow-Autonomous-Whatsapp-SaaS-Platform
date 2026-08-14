"""Ollama controller for MoE routing and model lifecycle management.

Handles permanent model (qwen3:8b) and hot-swap expert models
(qwen2.5:3b, qwen2.5:1.5b) with VRAM-aware loading/unloading.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from pydantic import BaseModel, Field

from app.core.ollama_client import get_ollama_client

logger = logging.getLogger(__name__)


class RouterOutput(BaseModel):
    """Output from the MoE intent router."""
    intent: str = Field(description=" classified intent: new_order, voice, query, etc.")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Classification confidence")
    required_expert: str | None = Field(
        default=None,
        description="Expert model to trigger (qwen2.5:3b or qwen2.5:1.5b)",
    )
    human_handoff: bool = Field(
        default=False,
        description="Whether to trigger human handoff (e.g., angry sentiment)",
    )


class OrderOutput(BaseModel):
    """Output from the item extractor expert."""
    items: list[str] = Field(default_factory=list, description="Ordered item names")
    subtotal: float = Field(default=0.0, description="Order subtotal")
    warnings: list[str] = Field(default_factory=list, description="Validation warnings")


class VoiceOutput(BaseModel):
    """Output from the voice parser expert."""
    cleaned_text: str = Field(description="Cleaned and normalized transcript")
    corrections: list[str] = Field(default_factory=list, description="Applied corrections")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Parsing confidence")


class OllamaController:
    """Controller for managing MoE model routing and lifecycle."""
    
    PERMANENT_MODELS = {"qwen3:8b"}
    HOTSWAP_MODELS = {"qwen2.5:3b", "qwen2.5:1.5b"}
    
    # VRAM footprints in GB (from config)
    MODEL_VRAM: dict[str, float] = {
        "qwen3:8b": 5.2,
        "qwen2.5:3b": 2.1,
        "qwen2.5:1.5b": 1.0,
    }
    
    def __init__(self) -> None:
        self.ollama_client = get_ollama_client()
        self._loaded_hotswap: set[str] = set()
    
    async def route(self, message: str, customer_context: dict[str, Any]) -> RouterOutput:
        """Route a customer message using qwen3:8b.
        
        Classifies intent, sentiment, urgency, and language.
        """
        prompt = self._build_router_prompt(message, customer_context)
        result = await self._generate("qwen3:8b", prompt, system=self._get_router_system())
        return self._parse_router_output(result)
    
    async def extract_items(
        self, message: str, menu_context: list[dict[str, Any]]
    ) -> OrderOutput:
        """Extract order items using qwen2.5:3b with menu context."""
        await self._load_hotswap("qwen2.5:3b")
        try:
            prompt = self._build_item_extractor_prompt(message, menu_context)
            result = await self._generate("qwen2.5:3b", prompt, system=self._get_item_extractor_system())
            return self._parse_order_output(result)
        finally:
            # Unload after 60s idle - we unload immediately after use
            await self._unload_hotswap("qwen2.5:3b")
    
    async def parse_voice(self, raw_transcript: str) -> VoiceOutput:
        """Parse voice transcript using qwen2.5:1.5b."""
        await self._load_hotswap("qwen2.5:1.5b")
        try:
            prompt = self._build_voice_parser_prompt(raw_transcript)
            result = await self._generate("qwen2.5:1.5b", prompt, system=self._get_voice_parser_system())
            return self._parse_voice_output(result)
        finally:
            await self._unload_hotswap("qwen2.5:1.5b")
    
    async def _load_hotswap(self, model_name: str) -> None:
        """Load a hot-swap expert model if not already loaded."""
        if model_name in self._loaded_hotswap:
            return
        
        # Check VRAM headroom
        vram_needed = self.MODEL_VRAM.get(model_name, 0)
        if not await self.ollama_client.ensure_vram_headroom(vram_needed, 11.5):
            # Try unloading other hot-swap models
            for other in self.HOTSWAP_MODELS:
                if other in self._loaded_hotswap and other != model_name:
                    await self._unload_hotswap(other)
        
        await self.ollama_client.unload(model_name)
        await self.ollama_client.generate(
            model=model_name,
            prompt="",
            keep_alive=60,  # Keep loaded for 60 seconds
            stream=False,
        )
        self._loaded_hotswap.add(model_name)
        logger.info("Loaded hot-swap model %s", model_name)
    
    async def _unload_hotswap(self, model_name: str) -> None:
        """Unload a hot-swap expert model."""
        if model_name not in self._loaded_hotswap:
            return
        
        await self.ollama_client.unload(model_name)
        self._loaded_hotswap.discard(model_name)
        logger.info("Unloaded hot-swap model %s", model_name)
    
    async def _generate(
        self, model: str, prompt: str, system: str | None = None,
    ) -> dict[str, Any]:
        """Generate text using the specified model."""
        client = get_ollama_client()
        return await client.generate(
            model=model,
            prompt=prompt,
            system=system,
            format="json",
            temperature=0.3,
            keep_alive=0,  # Unload after generation
        )
    
    def _build_router_prompt(self, message: str, customer_context: dict[str, Any]) -> str:
        """Build the router classification prompt."""
        return f"""Classify the following customer message for a pizza order system.

Message: "{message}"
Customer context: {customer_context}

Return a JSON with fields:
- intent: one of "new_order", "voice", "query", "complaint"
- sentiment: one of "happy", "neutral", "angry", "sad"
- urgency: one of "low", "medium", "high"
- language: "en" or "other"
- confidence: float 0-1

Example: {{"intent": "new_order", "sentiment": "neutral", "urgency": "medium", "language": "en", "confidence": 0.95}}"""
    
    def _get_router_system(self) -> str:
        """Get the router system prompt."""
        from app.moe.prompts import router_system
        return router_system
    
    def _build_item_extractor_prompt(
        self, message: str, menu_context: list[dict[str, Any]]
    ) -> str:
        """Build the item extractor prompt with menu context."""
        menu_text = "\n".join([
            f"- {item['name']} (${item.get('price', '?')})" 
            for item in menu_context[:10]
        ])
        
        return f"""Extract pizza order items from this customer message.

Customer message: "{message}"
Available menu items:
{menu_text}

Return a JSON with fields:
- items: list of item names (only from the available menu above)
- subtotal: float total price
- warnings: list of validation warnings (e.g., "item not found", "invalid quantity")

Unit counting: "three large pepperoni" -> items: ["Pepperoni"], quantities handled internally.
If no valid items found, return items: [], subtotal: 0.0, warnings: []"""
    
    def _get_item_extractor_system(self) -> str:
        """Get the item extractor system prompt."""
        from app.moe.prompts import item_extractor_system
        return item_extractor_system
    
    def _build_voice_parser_prompt(self, raw_transcript: str) -> str:
        """Build the voice parser prompt."""
        return f"""Clean and normalize this Whisper voice transcript for a pizza order system.

Raw transcript: "{raw_transcript}"

Return a JSON with fields:
- cleaned_text: the cleaned, normalized text
- corrections: list of corrections made (filler removal, homophone fixes, number normalization)
- confidence: float 0-1

Handle:
- Filler words: "um", "ah", "er", "like", "you know"
- Homophones: "to/two/to", "your/you're", "there/their/they're"
- Number normalization: "three" -> 3, "large" -> quantity context
- Pizza-specific terms: "pepperoni", "extra cheese", "large size"""
    
    def _get_voice_parser_system(self) -> str:
        """Get the voice parser system prompt."""
        from app.moe.prompts import voice_parser_system
        return voice_parser_system
    
    def _parse_router_output(self, result: dict[str, Any]) -> RouterOutput:
        """Parse the router LLM output."""
        try:
            data = result.get("response", {})
            if isinstance(data, str):
                data = eval(data)  # Safe for controlled output
            return RouterOutput(
                intent=data.get("intent", "query"),
                confidence=data.get("confidence", 1.0),
                required_expert=data.get("required_expert"),
                human_handoff=data.get("human_handoff", False),
            )
        except Exception:
            return RouterOutput(intent="query", confidence=1.0)
    
    def _parse_order_output(self, result: dict[str, Any]) -> OrderOutput:
        """Parse the item extractor LLM output."""
        try:
            data = result.get("response", {})
            if isinstance(data, str):
                data = eval(data)
            return OrderOutput(
                items=data.get("items", []),
                subtotal=data.get("subtotal", 0.0),
                warnings=data.get("warnings", []),
            )
        except Exception:
            return OrderOutput(items=[], subtotal=0.0, warnings=["parse error"])
    
    def _parse_voice_output(self, result: dict[str, Any]) -> VoiceOutput:
        """Parse the voice parser LLM output."""
        try:
            data = result.get("response", {})
            if isinstance(data, str):
                data = eval(data)
            return VoiceOutput(
                cleaned_text=data.get("cleaned_text", ""),
                corrections=data.get("corrections", []),
                confidence=data.get("confidence", 1.0),
            )
        except Exception:
            return VoiceOutput(cleaned_text="", corrections=[], confidence=1.0)