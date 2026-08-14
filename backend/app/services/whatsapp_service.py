"""WhatsApp message parsing and pipeline queue service."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class WhatsAppMessage:
    """Represents a parsed WhatsApp message."""
    
    def __init__(
        self,
        wa_id: str,
        message_type: str,
        timestamp: str,
        text: Optional[str] = None,
        voice_id: Optional[str] = None,
        voice_duration: Optional[int] = None,
        location_lat: Optional[float] = None,
        location_lon: Optional[float] = None,
        location_name: Optional[str] = None,
        button_title: Optional[str] = None,
        button_payload: Optional[str] = None,
    ):
        self.wa_id = wa_id
        self.message_type = message_type
        self.timestamp = timestamp
        self.text = text
        self.voice_id = voice_id
        self.voice_duration = voice_duration
        self.location_lat = location_lat
        self.location_lon = location_lon
        self.location_name = location_name
        self.button_title = button_title
        self.button_payload = button_payload
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "wa_id": self.wa_id,
            "message_type": self.message_type,
            "timestamp": self.timestamp,
            "text": self.text,
            "voice_id": self.voice_id,
            "voice_duration": self.voice_duration,
            "location_lat": self.location_lat,
            "location_lon": self.location_lon,
            "location_name": self.location_name,
            "button_title": self.button_title,
            "button_payload": self.button_payload,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WhatsAppMessage":
        """Create from dictionary."""
        return cls(
            wa_id=data.get("wa_id", ""),
            message_type=data.get("message_type", "text"),
            timestamp=data.get("timestamp", ""),
            text=data.get("text"),
            voice_id=data.get("voice_id"),
            voice_duration=data.get("voice_duration"),
            location_lat=data.get("location_lat"),
            location_lon=data.get("location_lon"),
            location_name=data.get("location_name"),
            button_title=data.get("button_title"),
            button_payload=data.get("button_payload"),
        )


async def process_whatsapp_message(message: WhatsAppMessage) -> str:
    """Process a WhatsApp message through the 7-stage pipeline.
    
    Returns the conversation ID or tracking ID.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    
    orchestrator = PipelineOrchestrator()
    await orchestrator.initialize()
    
    # Start pipeline from appropriate stage based on message type
    if message.message_type == "voice":
        # Voice messages start with voice parsing
        result = await orchestrator.run_pipeline(
            wa_id=message.wa_id,
            initial_stage="s00_voice_parse",
            voice_id=message.voice_id,
            voice_duration=message.voice_duration,
        )
    elif message.message_type == "location":
        # Location messages start with routing/confirmation
        result = await orchestrator.run_pipeline(
            wa_id=message.wa_id,
            initial_stage="s03_routing",
            location_lat=message.location_lat,
            location_lon=message.location_lon,
            location_name=message.location_name,
        )
    elif message.message_type == "button":
        # Button replies continue from confirmation stage
        result = await orchestrator.run_pipeline(
            wa_id=message.wa_id,
            initial_stage="s04_confirmation",
            button_reply=message.button_payload,
        )
    else:
        # Text messages start with intake
        result = await orchestrator.run_pipeline(
            wa_id=message.wa_id,
            initial_stage="s01_intake",
            text=message.text,
        )
    
    return result


async def handle_button_reply(
    wa_id: str, 
    button_payload: str, 
    current_stage: str
) -> str:
    """Handle button reply from confirmation stage."""
    from app.pipeline.orchestrator import PipelineOrchestrator
    
    orchestrator = PipelineOrchestrator()
    await orchestrator.initialize()
    
    return await orchestrator.continue_pipeline(
        wa_id=wa_id,
        stage=current_stage,
        button_reply=button_payload,
    )