"""Voice parser expert for cleaning Whisper transcripts.

Inherits BaseExpert and uses qwen2.5:1.5b via Ollama controller.
Handles filler removal, homophone fixing, and number normalization
for pizza order voice transcripts.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, List

from pydantic import BaseModel, Field

from app.moe.experts.base import BaseExpert, CleanedVoice

logger = logging.getLogger(__name__)


class VoiceParserExpert(BaseExpert):
    """Expert for parsing and cleaning Whisper voice transcripts.
    
    Uses qwen2.5:1.5b model for transcript cleaning.
    Handles filler removal, homophone fixes, and number normalization.
    """
    
    name: str = Field(default="voice_parser", description="Voice parser expert name")
    vram_gb: float = Field(default=1.0, description="VRAM footprint for qwen2.5:1.5b")
    
    async def initialize(self) -> None:
        """Initialize the voice parser expert."""
        await super().initialize()
        logger.info("Voice parser expert initialized")
    
    async def process(
        self, 
        raw_transcript: str
    ) -> CleanedVoice:
        """Clean and normalize a Whisper voice transcript.
        
        Args:
            raw_transcript: Raw Whisper transcript text
            
        Returns:
            CleanedVoice with cleaned_text, corrections, and confidence
        """
        from app.moe.ollama_controller import OllamaController
        
        controller = (
            await OllamaController.get_controller() 
            if self.controller is None 
            else self.controller
        )
        
        # Load the qwen2.5:1.5b expert
        await controller._load_hotswap("qwen2.5:1.5b")
        try:
            # Build prompt with raw transcript
            prompt = self._build_prompt(raw_transcript)
            
            # Generate using qwen2.5:1.5b with JSON output
            result = await controller._generate(
                "qwen2.5:1.5b", prompt, 
                system=self._get_system_prompt(),
            )
            
            # Parse the output
            parsed = controller._parse_voice_output(result)
            
            return parsed
        finally:
            await controller._unload_hotswap("qwen2.5:1.5b")
    
    def _build_prompt(self, raw_transcript: str) -> str:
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
    
    def _get_system_prompt(self) -> str:
        """Get the voice parser system prompt from prompts file."""
        from app.moe.prompts import voice_parser_system
        return voice_parser_system