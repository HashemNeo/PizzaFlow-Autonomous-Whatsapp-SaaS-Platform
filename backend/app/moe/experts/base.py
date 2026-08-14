"""Base expert class for all MoE experts.

Defines the common interface and VRAM management for expert models.
All experts must inherit from BaseExpert and implement the
process method for their specific task.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.moe.ollama_controller import (
    OllamaController,
    OrderOutput,
    VoiceOutput,
    RouterOutput,
)


logger = logging.getLogger(__name__)


class BaseExpert(BaseModel):
    """Base class for all MoE experts."""
    
    name: str = Field(default="base_expert", description="Expert identifier")
    controller: OllamaController | None = Field(
        default=None,
        description="Reference to the MoE controller",
    )
    
    # VRAM footprint in GB
    vram_gb: float = Field(
        default=0.0,
        description="VRAM footprint for this expert type",
    )
    
    class Config:
        """Pydantic config."""
        arbitrary_types_allowed = True
    
    async def initialize(self) -> None:
        """Initialize the expert. Called once on creation."""
        if self.controller is None:
            self.controller = await __import__(
                "app.moe.ollama_controller", fromlist=["OllamaController"]
            ).get_controller()
        logger.info("Initializing expert %s", self.name)
    
    async def process(self, *args: Any, **kwargs: Any) -> Any:
        """Process the input and return output.
        
        Subclasses must implement this method.
        """
        raise NotImplementedError("Subclasses must implement process()")
    
    async def load(self) -> None:
        """Load the expert model into VRAM."""
        if self.controller:
            await self.controller._load_hotswap(self.name)
    
    async def unload(self) -> None:
        """Unload the expert model from VRAM."""
        if self.controller:
            await self.controller._unload_hotswap(self.name)
    
    def get_vram(self) -> float:
        """Return the VRAM footprint for this expert."""
        return self.vram_gb


class ParsedOrder(BaseModel):
    """Structured pizza order from item extractor."""
    items: list[str] = Field(
        default_factory=list,
        description="List of ordered item names",
    )
    subtotal: float = Field(
        default=0.0,
        description="Order subtotal in USD",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Validation warnings",
    )
    quantities: dict[str, int] = Field(
        default_factory=dict,
        description="Item name -> quantity mapping",
    )


class CleanedVoice(BaseModel):
    """Cleaned and normalized voice transcript from parser."""
    cleaned_text: str = Field(
        description="Cleaned and normalized transcript text",
    )
    corrections: list[str] = Field(
        default_factory=list,
        description="List of corrections applied",
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Parsing confidence (0-1)",
    )