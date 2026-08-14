"""Stage 00: Voice Parse - Transcribe voice and clean text.

Process: faster-whisper CPU transcription -> qwen2.5:1.5b cleaner
Output: cleaned_text, corrections, confidence
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.moe.ollama_controller import VoiceOutput, get_ollama_client

logger = logging.getLogger(__name__)


class VoiceParseResult(BaseModel):
    """Result from voice parse stage."""
    cleaned_text: str = Field(default="", description="Cleaned and normalized transcript")
    corrections: list[str] = Field(default_factory=list, description="List of corrections applied")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Parsing confidence")
    raw_transcript: str = Field(default="", description="Original Whisper transcript")


async def parse_voice_transcript(
    raw_transcript: str,
    ollama_client=None,
) -> VoiceParseResult:
    """Parse and clean a voice transcript.
    
    Process:
    1. Use faster-whisper (CPU) for initial transcription
    2. Call qwen2.5:1.5b to clean and normalize
    
    Args:
        raw_transcript: Raw Whisper transcript text
        ollama_client: Optional Ollama client instance
        
    Returns:
        VoiceParseResult with cleaned text and corrections
    """
    if ollama_client is None:
        ollama_client = get_ollama_client()
    
    # Step 1: Clean using qwen2.5:1.5b (if Whisper was already used, 
    # we're just doing the LLM cleaning step)
    prompt = f"""Clean and normalize this Whisper voice transcript for a pizza order system.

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
    
    try:
        result = await ollama_client.generate(
            model="qwen2.5:1.5b",
            prompt=prompt,
            system="You are a pizza order transcript cleaner.",
            format="json",
            temperature=0.3,
        )
        
        import json
        parsed = json.loads(result.get("response", "{}"))
        
        return VoiceParseResult(
            cleaned_text=parsed.get("cleaned_text", ""),
            corrections=parsed.get("corrections", []),
            confidence=parsed.get("confidence", 1.0),
            raw_transcript=raw_transcript,
        )
    except Exception as e:
        logger.error(f"Voice parse error: {e}")
        return VoiceParseResult(
            cleaned_text=raw_transcript,
            corrections=[],
            confidence=0.0,
            raw_transcript=raw_transcript,
        )


async def handle_voice_parse_stage(
    stage: str,
    voice_id: str = None,
    voice_duration: int = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the voice parse stage.
    
    In a full implementation, this would:
    1. Download the voice message from Meta using voice_id
    2. Transcribe with faster-whisper CPU
    3. Clean with qwen2.5:1.5b
    
    For now, simulates the process.
    """
    from app.services.whatsapp_service import WhatsAppMessage
    
    # Get the raw transcript - in production, this would come from
    # downloading and transcribing the voice message
    # For demo, we'll use a placeholder
    raw_transcript = kwargs.get("sample_text", "")
    
    # Parse the voice transcript
    result = await parse_voice_transcript(raw_transcript)
    
    # Prepare next stage data
    next_data = {
        "cleaned_text": result.cleaned_text,
        "corrections": result.corrections,
        "confidence": result.confidence,
    }
    
    # Update conversation state
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    if orchestrator:
        await orchestrator._set_current_stage(kwargs.get("wa_id", ""), STAGE_INTAKE)
    
    return {
        "next_stage": STAGE_INTAKE,
        "voice_parse_result": result,
        **next_data,
    }