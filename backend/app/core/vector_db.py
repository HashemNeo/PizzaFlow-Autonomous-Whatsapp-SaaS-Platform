"""Async Qdrant vector DB client with pizza-schema helpers."""

from __future__ import annotations

import logging
import math
from typing import Any

from qdrant_client import AsyncQdrantClient as QdrantClient
from qdrant_client.http import models as qdrant_models

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()


class QdrantVectorDB:
    """Thin async wrapper around Qdrant with pizza-schema helpers."""

    def __init__(
        self,
        url: str | None = None,
        api_key: str | None = None,
        vector_size: int | None = None,
    ) -> None:
        self._url = url or settings.QDRANT_URL
        self._api_key = api_key or settings.QDRANT_API_KEY
        self._vector_size = vector_size or settings.QDRANT_VECTOR_SIZE
        self._client: QdrantClient | None = None

    @property
    def client(self) -> QdrantClient:
        """Lazily construct the async Qdrant client."""
        if self._client is None:
            kwargs: dict[str, Any] = {"url": self._url}
            if self._api_key:
                kwargs["api_key"] = self._api_key
            self._client = QdrantClient(**kwargs)
        return self._client

    async def close(self) -> None:
        """Close the underlying async client."""
        if self._client is not None:
            await self._client.close()
            self._client = None

    # ------------------------------------------------------------------
    # Collection helpers
    # ------------------------------------------------------------------
    def collection_name(self, store_id: int | str) -> str:
        """Qdrant collection for a store: ``store_{store_id}``."""
        return f"store_{store_id}"

    async def ensure_collection(self, store_id: int | str) -> str:
        """Create ``store_{store_id}`` with 1024-dim cosine vectors + payload indexes
        if it does not already exist."""
        name = self.collection_name(store_id)
        collections = await self.client.get_collections()
        existing = {c.name for c in collections.collections}

        if name not in existing:
            await self.client.create_collection(
                collection_name=name,
                vectors_config=qdrant_models.VectorParams(
                    size=self._vector_size,
                    distance=qdrant_models.Distance.COSINE,
                ),
            )
            await self._create_payload_indexes(name)
            logger.info("Created Qdrant collection %s", name)
        return name

    async def _create_payload_indexes(self, collection: str) -> None:
        """Create payload indexes for the pizza schema fields."""
        for field in (
            "context_type",
            "category",
            "customer_id",
            "branch_id",
        ):
            try:
                await self.client.create_payload_index(
                    collection_name=collection,
                    field_name=field,
                    field_schema=qdrant_models.PayloadSchemaType.KEYWORD,
                )
            except Exception:
                logger.warning("Could not create index on %s", field, exc_info=True)

    # ------------------------------------------------------------------
    # Upsert
    # ------------------------------------------------------------------
    async def upsert_points(
        self,
        store_id: int | str,
        vectors: list[list[float]],
        payloads: list[dict[str, Any]],
        ids: list[str] | list[int] | None = None,
    ) -> None:
        """Upsert points into the store collection."""
        collection = await self.ensure_collection(store_id)
        points = []
        for i, (vector, payload) in enumerate(zip(vectors, payloads)):
            point_id = ids[i] if ids else payload.get("item_id") or payload.get("id")
            if point_id is None:
                raise ValueError("Each point needs an id (ids or payload item_id)")
            points.append(
                qdrant_models.PointStruct(
                    id=point_id,
                    vector=vector,
                    payload=payload,
                )
            )
        await self.client.upsert(collection_name=collection, points=points)
        logger.info("Upserted %d points into %s", len(points), collection)

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    async def search(
        self,
        store_id: int | str,
        vector: list[float],
        filters: dict[str, Any] | None = None,
        top_k: int = 5,
        boost_interaction_count: float = 0.1,
    ) -> list[dict[str, Any]]:
        """Hybrid search: vector similarity + payload filters + boost.

        Optionally boosts results by their ``interaction_count`` payload
        value via ``score * (1 + log(1 + count) * boost_factor)``.
        """
        collection = await self.ensure_collection(store_id)
        query_filter = self._build_filter(filters or {})

        raw = await self.client.query_points(
            collection_name=collection,
            query=vector,
            query_filter=query_filter,
            limit=top_k,
            with_payload=True,
        )

        results = []
        for point in raw.points:
            payload = point.payload or {}
            score = point.score
            interaction_count = payload.get("interaction_count", 0)
            try:
                interaction_count = int(interaction_count)
            except (TypeError, ValueError):
                interaction_count = 0
            boosted = score * (1 + math.log1p(interaction_count) * boost_interaction_count)
            results.append(
                {
                    "id": point.id,
                    "score": score,
                    "boosted_score": boosted,
                    "payload": payload,
                }
            )

        # Re-sort by boosted score
        results.sort(key=lambda r: r["boosted_score"], reverse=True)
        return results[:top_k]

    def _build_filter(self, filters: dict[str, Any]) -> qdrant_models.Filter | None:
        """Convert a plain dict of equality filters into Qdrant conditions."""
        conditions: list[qdrant_models.FieldCondition] = []
        for field, value in filters.items():
            if value is None:
                continue
            conditions.append(
                qdrant_models.FieldCondition(
                    key=field,
                    match=qdrant_models.MatchValue(value=value),
                )
            )
        if not conditions:
            return None
        return qdrant_models.Filter(must=conditions)


_db: QdrantVectorDB | None = None


def get_qdrant_client() -> QdrantVectorDB:
    """Return a process-wide shared QdrantVectorDB instance."""
    global _db
    if _db is None:
        _db = QdrantVectorDB()
    return _db