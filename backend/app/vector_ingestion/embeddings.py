"""Batch embedding helpers using qwen3-embedding:0.6b (CPU-only).

Caches frequent embeddings in Redis and provides both single-text and
batch-text APIs used by the ingestion and search pipelines.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings
from app.core.ollama_client import get_ollama_client

logger = logging.getLogger(__name__)

settings = get_settings()

EMBEDDING_MODEL = settings.OLLAMA_EMBEDDING_MODEL  # qwen3-embedding:0.6b
EMBEDDING_DIM = settings.QDRANT_VECTOR_SIZE  # 1024
BATCH_SIZE = settings.EMBEDDING_BATCH_SIZE  # 16

_redis: aioredis.Redis | None = None


def _get_redis() -> aioredis.Redis:
    """Return a cached async Redis client used for embedding caching."""
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis


async def embed_text(text: str) -> list[float]:
    """Embed a single text via Ollama qwen3-embedding:0.6b."""
    return (await embed_texts([text]))[0]


async def embed_texts(texts: list[str], batch_size: int | None = None) -> list[list[float]]:
    """Embed a list of texts in batches, caching each batch in Redis.

    Args:
        texts: List of input strings.
        batch_size: Optional override of the default batch size.

    Returns:
        List of embedding vectors (one per input text).
    """
    if not texts:
        return []

    size = batch_size or BATCH_SIZE
    client = await get_ollama_client()
    redis_client = _get_redis()

    vectors: list[list[float]] = []
    for i in range(0, len(texts), size):
        batch = texts[i : i + size]
        vectors.extend(await _embed_batch(client, redis_client, batch))
    return vectors


async def _embed_batch(
    client: Any,
    redis_client: aioredis.Redis,
    texts: list[str],
) -> list[list[float]]:
    """Embed one batch with Redis cache-hit short-circuit."""
    cache_key = _cache_key(texts)

    cached = await redis_client.get(cache_key)
    if cached:
        logger.debug("Redis cache hit for embedding batch (%d texts)", len(texts))
        return json.loads(cached)

    embeddings = await client.embed(EMBEDDING_MODEL, texts)

    try:
        await redis_client.set(
            cache_key,
            json.dumps(embeddings),
            ex=settings.REDIS_EMBEDDING_CACHE_TTL,
        )
    except Exception:
        logger.warning("Failed to cache embeddings in Redis", exc_info=True)

    return embeddings


def _cache_key(texts: list[str]) -> str:
    """Deterministic SHA-256 cache key for a batch of texts."""
    payload = json.dumps(texts, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return f"embed:{hashlib.sha256(payload).hexdigest()}"