"""Pipeline orchestrator for the 7-stage pizza delivery flow.

Manages conversation state via Redis and orchestrates transitions
between the 7 pipeline stages: VOICE_PARSE -> INTAKE -> EXTRACTION 
-> ROUTING -> CONFIRMATION -> FULFILLMENT -> POST_DELIVERY.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, Optional, Callable, Awaitable

from redis.asyncio import Redis

from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


# Stage constants
STAGE_VOICE_PARSE = "s00_voice_parse"
STAGE_INTAKE = "s01_intake"
STAGE_EXTRACTION = "s02_extraction"
STAGE_ROUTING = "s03_routing"
STAGE_CONFIRMATION = "s04_confirmation"
STAGE_FULFILLMENT = "s05_fulfillment"
STAGE_POST_DELIVERY = "s06_post_delivery"

ALL_STAGES = [
    STAGE_VOICE_PARSE,
    STAGE_INTAKE,
    STAGE_EXTRACTION,
    STAGE_ROUTING,
    STAGE_CONFIRMATION,
    STAGE_FULFILLMENT,
    STAGE_POST_DELIVERY,
]

# Timeout configuration
INACTIVITY_TIMEOUT_SECONDS = 600  # 10 minutes


class PipelineOrchestrator:
    """Orchestrates the 7-stage pizza delivery pipeline."""
    
    def __init__(self):
        self.redis: Optional[Redis] = None
        self._stage_handlers: Dict[str, Callable] = {}
        self._initialize_stage_handlers()
    
    def _initialize_stage_handlers(self) -> None:
        """Initialize stage transition handlers."""
        self._stage_handlers = {
            STAGE_VOICE_PARSE: self._handle_voice_parse,
            STAGE_INTAKE: self._handle_intake,
            STAGE_EXTRACTION: self._handle_extraction,
            STAGE_ROUTING: self._handle_routing,
            STAGE_CONFIRMATION: self._handle_confirmation,
            STAGE_FULFILLMENT: self._handle_fulfillment,
            STAGE_POST_DELIVERY: self._handle_post_delivery,
        }
    
    async def initialize(self) -> None:
        """Initialize Redis connection."""
        if self.redis is None:
            self.redis = Redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        # Ensure collections exist
        logger.info("PipelineOrchestrator initialized")
    
    async def close(self) -> None:
        """Close Redis connection."""
        if self.redis:
            await self.redis.close()
            self.redis = None
    
    def _get_conversation_key(self, wa_id: str) -> str:
        """Get Redis key for conversation state."""
        return f"conv:{wa_id}"
    
    async def _get_current_stage(self, wa_id: str) -> str:
        """Get current stage for a conversation."""
        key = self._get_conversation_key(wa_id)
        stage = await self.redis.get(key)
        return stage or STAGE_VOICE_PARSE  # Start fresh if no state
    
    async def _set_current_stage(self, wa_id: str, stage: str) -> None:
        """Set current stage for a conversation."""
        key = self._get_conversation_key(wa_id)
        await self.redis.set(key, stage)
    
    async def _get_timeout_time(self, wa_id: str) -> Optional[float]:
        """Get timeout expiration time for a conversation."""
        key = f"timeout:{wa_id}"
        return await self.redis.get(key)
    
    async def _set_timeout_time(self, wa_id: str, timeout_at: float) -> None:
        """Set timeout expiration time for a conversation."""
        key = f"timeout:{wa_id}"
        await self.redis.set(key, timeout_at, ex=INACTIVITY_TIMEOUT_SECONDS + 60)
    
    async def _check_timeout(self, wa_id: str) -> bool:
        """Check if conversation has timed out. Returns True if timed out."""
        timeout_at = await self._get_timeout_time(wa_id)
        if timeout_at is None:
            return False
        return time.time() > float(timeout_at)
    
    async def _reset_timeout(self, wa_id: str) -> None:
        """Reset the inactivity timeout for a conversation."""
        key = f"timeout:{wa_id}"
        await self.redis.set(key, time.time() + INACTIVITY_TIMEOUT_SECONDS)
    
    async def run_pipeline(
        self,
        wa_id: str,
        initial_stage: str,
        **kwargs: Any,
    ) -> str:
        """Run the full pipeline from the initial stage.
        
        Args:
            wa_id: WhatsApp user ID
            initial_stage: Stage to start from
            **kwargs: Stage-specific parameters
            
        Returns:
            Tracking/conversation ID
        """
        # Check for timeout
        if await self._check_timeout(wa_id):
            # Abandon cart, send reminder
            logger.info(f"Conversation {wa_id} timed out, abandoning")
            await self._abandon_cart(wa_id)
            return ""
        
        # Reset timeout on activity
        await self._reset_timeout(wa_id)
        
        current_stage = initial_stage
        
        while current_stage and current_stage in ALL_STAGES:
            # Execute stage handler
            handler = self._stage_handlers[current_stage]
            result = await handler(current_stage, **kwargs)
            
            # Store stage result if applicable
            if result and "conv_id" in result:
                await self._set_current_stage(wa_id, current_stage)
            
            # Determine next stage
            current_stage = result.get("next_stage") if isinstance(result, dict) else None
            
            # If stage transition is None or invalid, break
            if current_stage not in ALL_STAGES and current_stage is not None:
                logger.warning(
                    f"Invalid stage transition from {current_stage}, "
                    f"ending pipeline for {wa_id}"
                )
                break
        
        # Final stage reached - return tracking ID
        conv_key = self._get_conversation_key(wa_id)
        tracking_id = await self.redis.get(conv_key)
        
        logger.info(f"Pipeline completed for {wa_id}, tracking_id={tracking_id}")
        return tracking_id or wa_id
    
    async def continue_pipeline(
        self,
        wa_id: str,
        stage: str,
        **kwargs: Any,
    ) -> str:
        """Continue pipeline from a specific stage (e.g., button reply).
        
        Args:
            wa_id: WhatsApp user ID
            stage: Current stage to continue from
            **kwargs: Stage-specific parameters
            
        Returns:
            Tracking/conversation ID
        """
        # Check for timeout
        if await self._check_timeout(wa_id):
            logger.info(f"Conversation {wa_id} timed out, abandoning")
            await self._abandon_cart(wa_id)
            return ""
        
        # Reset timeout on activity
        await self._reset_timeout(wa_id)
        
        current_stage = stage
        
        # Continue through stages
        while current_stage and current_stage in ALL_STAGES:
            handler = self._stage_handlers[current_stage]
            result = await handler(current_stage, **kwargs)
            
            if result and "next_stage" in result:
                current_stage = result["next_stage"]
            else:
                break
        
        conv_key = self._get_conversation_key(wa_id)
        tracking_id = await self.redis.get(conv_key)
        
        logger.info(f"Pipeline continued for {wa_id}, tracking_id={tracking_id}")
        return tracking_id or wa_id
    
    async def _abandon_cart(self, wa_id: str) -> None:
        """Abandon cart and send reminder."""
        # Set status to abandoned
        key = self._get_conversation_key(wa_id)
        await self.redis.set(key, "abandoned")
        
        # TODO: Send reminder message via WhatsApp
        logger.info(f"Abandoned cart for {wa_id}, sending reminder")