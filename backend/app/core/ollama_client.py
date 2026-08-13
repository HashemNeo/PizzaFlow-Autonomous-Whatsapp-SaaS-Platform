"""Async HTTP client for Ollama with VRAM-aware model management.

Provides text generation, batch embedding, model unloading, and
resident-model inspection for the Pizza Flow MoE backend.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


class OllamaClient:
    """Async wrapper around the Ollama HTTP API."""

    def __init__(
        self,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self._base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self._timeout = timeout or settings.OLLAMA_TIMEOUT_SECONDS
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Lazily create the underlying httpx client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=self._timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()

    # ------------------------------------------------------------------
    # Text generation
    # ------------------------------------------------------------------
    async def generate(
        self,
        model: str,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        format: str | dict | None = None,
        num_ctx: int | None = None,
        keep_alive: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Generate text via Ollama /api/generate.

        Args:
            model: Ollama model name (e.g. ``qwen3:8b``).
            prompt: User prompt.
            system: Optional system prompt.
            temperature: Sampling temperature.
            format: JSON schema identifier or dict for structured output.
            num_ctx: Context window length in tokens.
            keep_alive: Keep model loaded for this many seconds (or 0 to unload).
            options: Additional Ollama options (e.g. ``num_predict``).
        """
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
        }
        if system is not None:
            payload["system"] = system
        payload["options"] = options or {}
        if temperature is not None:
            payload["options"]["temperature"] = temperature
        if num_ctx is not None:
            payload["options"]["num_ctx"] = num_ctx
        if format is not None:
            payload["format"] = format
        if keep_alive is not None:
            payload["keep_alive"] = keep_alive

        resp = await self.client.post("/api/generate", json=payload)
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------
    async def embed(self, model: str, texts: list[str]) -> list[list[float]]:
        """Embed a batch of strings using Ollama /api/embed.

        Args:
            model: Embedding model name (e.g. ``qwen3-embedding:0.6b``).
            texts: Batch of input strings.

        Returns:
            List of embedding vectors (one per input string).
        """
        if not texts:
            return []

        resp = await self.client.post(
            "/api/embed",
            json={"model": model, "input": texts},
        )
        resp.raise_for_status()
        data = resp.json()
        return data["embeddings"]

    # ------------------------------------------------------------------
    # Model lifecycle
    # ------------------------------------------------------------------
    async def unload(self, model: str) -> dict[str, Any]:
        """Unload a model from VRAM by sending keep_alive=0."""
        resp = await self.client.post(
            "/api/generate",
            json={"model": model, "prompt": "", "keep_alive": 0, "stream": False},
        )
        resp.raise_for_status()
        return resp.json()

    async def get_loaded_models(self) -> list[dict[str, Any]]:
        """Return a list of currently resident models from /api/ps.

        Each dict has keys like ``name``, ``size_vram``, ``size``,
        ``details`` and ``expires_at``.
        """
        resp = await self.client.get("/api/ps")
        resp.raise_for_status()
        data = resp.json()
        return data.get("models", [])

    async def loaded_vram_gb(self) -> float:
        """Total VRAM (GB) consumed by currently resident models."""
        total = 0.0
        for model in await self.get_loaded_models():
            vram = model.get("size_vram") or model.get("size") or 0
            total += vram / (1024**3)
        return total

    # ------------------------------------------------------------------
    # VRAM tracking / guard
    # ------------------------------------------------------------------
    async def ensure_vram_headroom(
        self,
        model_vram_gb: float,
        threshold_gb: float | None = None,
    ) -> bool:
        """Verify loading ``model_vram_gb`` won't exceed the VRAM threshold.

        If current load + model would exceed the threshold, try unloading
        non-essential expert models first. Returns ``True`` when safe.

        Uses the same guard as the spec: never load ``qwen2.5:3b`` if
        ``qwen3:8b`` + expert usage would push past 11.5 GB.
        """
        threshold = threshold_gb or settings.VRAM_SAFE_THRESHOLD_GB
        current = await self.loaded_vram_gb()

        if current + model_vram_gb <= threshold:
            return True

        # Unload expert models to reclaim VRAM, then re-check.
        unloaded = await self._unload_experts()
        if unloaded:
            current = await self.loaded_vram_gb()
            return current + model_vram_gb <= threshold
        return False

    async def _unload_experts(self) -> bool:
        """Best-effort unload of expert models (``expert:*`` names)."""
        unloaded_any = False
        for model in await self.get_loaded_models():
            name = model.get("name", "")
            if name.startswith("expert:"):
                try:
                    await self.unload(name)
                    unloaded_any = True
                    logger.info("Unloaded expert %s to reclaim VRAM", name)
                except Exception:
                    logger.warning("Failed to unload expert %s", name, exc_info=True)
        return unloaded_any


_client: OllamaClient | None = None
_lock = asyncio.Lock()


async def get_ollama_client() -> OllamaClient:
    """Return a process-wide shared OllamaClient (created on first call)."""
    global _client
    if _client is None:
        async with _lock:
            if _client is None:
                _client = OllamaClient()
    return _client