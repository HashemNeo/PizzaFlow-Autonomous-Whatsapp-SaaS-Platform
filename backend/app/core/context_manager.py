"""Context budget management with dynamic expansion based on loaded experts.

Implements the Stage 1 KV-cache math for ``qwen3:8b`` GQA:
0.075 MB per context token. The manager computes a safe context window
from available VRAM and can unload experts when a conversation grows
beyond the expansion trigger (default 20 turns).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from app.core.config import get_settings
from app.core.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

settings = get_settings()


@dataclass
class ContextBudgetManager:
    """Tracks loaded experts and computes safe/expandable context budgets."""

    base_model: str = "qwen3:8b"
    loaded_experts: dict[str, float] = field(default_factory=dict)
    conversation_turns: int = 0
    ollama_client: OllamaClient | None = None

    MAX_VRAM_GB: float = 16.0
    SAFE_THRESHOLD_GB: float = 11.5
    KV_CACHE_MB_PER_TOKEN: float = 0.075
    DEFAULT_CONTEXT_TOKENS: int = 8192
    MAX_CONTEXT_TOKENS: int = 32768
    EXPANSION_TRIGGER_TURNS: int = 20
    EXPANDED_CONTEXT_TOKENS: int = 16384

    def __post_init__(self) -> None:
        if self.ollama_client is None:
            self.ollama_client = OllamaClient()

    # ------------------------------------------------------------------
    # Expert bookkeeping
    # ------------------------------------------------------------------
    def register_expert(self, name: str, vram_gb: float) -> None:
        """Register a loaded expert along with its VRAM footprint."""
        self.loaded_experts[name] = vram_gb
        logger.debug("Registered expert %s (%.2f GB)", name, vram_gb)

    def unregister_expert(self, name: str) -> None:
        """Remove an expert that has been unloaded."""
        self.loaded_experts.pop(name, None)
        logger.debug("Unregistered expert %s", name)

    def expert_vram_gb(self) -> float:
        """Total VRAM consumed by all registered experts."""
        return sum(self.loaded_experts.values())

    # ------------------------------------------------------------------
    # Budget math
    # ------------------------------------------------------------------
    def get_max_context_tokens(self) -> int:
        """Safe context window given currently loaded experts.

        Uses KV math: each context token costs 0.075 MB for qwen3:8b GQA.
        The budget is remaining VRAM (threshold minus base model minus
        experts) converted to tokens, clamped to ``[DEFAULT, MAX]``.
        """
        used = settings.MODEL_VRAM_GB.get(self.base_model, 5.2)
        used += self.expert_vram_gb()
        available_mb = max((self.SAFE_THRESHOLD_GB - used) * 1024, 256.0)
        tokens = int(available_mb / self.KV_CACHE_MB_PER_TOKEN)
        tokens = min(tokens, self.MAX_CONTEXT_TOKENS)
        tokens = max(tokens, self.DEFAULT_CONTEXT_TOKENS)
        return tokens

    def get_context_overhead_tokens(self, expert_name: str, vram_gb: float) -> int:
        """Tokens that loading ``expert_name`` would remove from the budget."""
        used = settings.MODEL_VRAM_GB.get(self.base_model, 5.2)
        used += self.expert_vram_gb() + vram_gb
        available_mb = max((self.SAFE_THRESHOLD_GB - used) * 1024, 128.0)
        return int(available_mb / self.KV_CACHE_MB_PER_TOKEN)

    # ------------------------------------------------------------------
    # Dynamic expansion
    # ------------------------------------------------------------------
    def should_expand(self, length: int) -> bool:
        """Return True when a conversation exceeds the expansion trigger."""
        return length > self.EXPANSION_TRIGGER_TURNS

    async def expand_context_for_long_conversation(self, length: int) -> int:
        """Expand context for long conversations (>20 turns).

        Unloads registered experts to reclaim VRAM and returns an
        expanded token budget.
        """
        self.conversation_turns = length

        if not self.should_expand(length):
            return self.get_max_context_tokens()

        logger.info(
            "Conversation reached %d turns (>%d); expanding context by "
            "unloading experts",
            length,
            self.EXPANSION_TRIGGER_TURNS,
        )

        if self.ollama_client is not None:
            for expert in list(self.loaded_experts.keys()):
                try:
                    await self.ollama_client.unload(expert)
                except Exception:
                    logger.warning(
                        "Failed to unload expert %s during expansion",
                        expert,
                        exc_info=True,
                    )
                finally:
                    self.unregister_expert(expert)

        budget = max(self.get_max_context_tokens(), self.EXPANDED_CONTEXT_TOKENS)
        logger.info("Expanded context budget to %d tokens", budget)
        return budget


_manager: ContextBudgetManager | None = None
_manager_lock = asyncio.Lock()


async def get_context_manager() -> ContextBudgetManager:
    """Return a process-wide shared ContextBudgetManager."""
    global _manager
    if _manager is None:
        async with _manager_lock:
            if _manager is None:
                _manager = ContextBudgetManager()
    return _manager
