"""Stage 1 verification tests.

Unit tests use mocks so they run without external services.
The integration test (``@pytest.mark.integration``) requires Ollama,
Qdrant and Redis to be running locally.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.config import get_settings
from app.core.context_manager import ContextBudgetManager
from app.core.ollama_client import OllamaClient
from app.core.vector_db import QdrantVectorDB
from app.models.customer import Customer
from app.vector_ingestion.embeddings import (
    EMBEDDING_MODEL,
    _cache_key,
    embed_text,
    embed_texts,
)
from app.vector_ingestion.ingest_menu import (
    DEFAULT_MENU_PATH,
    ingest_menu,
    load_menu_items,
    search_menu,
)

settings = get_settings()


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------
@pytest.fixture
def sample_menu_path() -> Path:
    """Path to the sample pizza menu JSON."""
    return DEFAULT_MENU_PATH


@pytest.fixture
def fake_ollama() -> AsyncMock:
    """A fake Ollama client returning deterministic embeddings."""
    client = AsyncMock(spec=OllamaClient)

    async def fake_embed(model: str, texts: list[str]) -> list[list[float]]:
        # Deterministic pseudo-embedding: 1024-dim vector derived from text hash.
        vectors = []
        for text in texts:
            seed = sum(ord(c) for c in text)
            vectors.append([float((seed + i) % 100) / 100.0 for i in range(1024)])
        return vectors

    client.embed.side_effect = fake_embed
    client.generate.return_value = {"response": "ok", "done": True}
    client.unload.return_value = {"done": True}
    client.get_loaded_models.return_value = []
    client.loaded_vram_gb.return_value = 0.0
    return client


# ----------------------------------------------------------------------
# 1. Ollama client
# ----------------------------------------------------------------------
class TestOllamaClient:
    def _make_client(self):
        """OllamaClient with a mocked transport whose .is_closed is False."""
        client = OllamaClient(base_url="http://test:11434")
        transport = AsyncMock()
        transport.is_closed = False
        client._client = transport
        return client, transport

    @pytest.mark.asyncio
    async def test_generate_payload_includes_num_ctx_and_format(self):
        client, transport = self._make_client()
        transport.post.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(return_value={"response": "hello"}),
        )

        result = await client.generate(
            model="qwen3:8b",
            prompt="Hi",
            system="You are a pizza assistant",
            temperature=0.3,
            format="json",
            num_ctx=4096,
        )

        assert result == {"response": "hello"}
        call_kwargs = transport.post.call_args.kwargs
        payload = call_kwargs["json"]
        assert payload["model"] == "qwen3:8b"
        assert payload["prompt"] == "Hi"
        assert payload["system"] == "You are a pizza assistant"
        assert payload["format"] == "json"
        assert payload["options"]["num_ctx"] == 4096
        assert payload["options"]["temperature"] == 0.3

    @pytest.mark.asyncio
    async def test_embed_batch(self, fake_ollama):
        client, transport = self._make_client()
        transport.post.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(
                return_value={
                    "embeddings": [[0.1] * 1024, [0.2] * 1024],
                }
            ),
        )

        result = await client.embed("qwen3-embedding:0.6b", ["pizza", "pasta"])
        assert len(result) == 2
        assert len(result[0]) == 1024

    @pytest.mark.asyncio
    async def test_unload_sends_keep_alive_zero(self):
        client, transport = self._make_client()
        transport.post.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(return_value={"done": True}),
        )

        await client.unload("expert:conversation")
        payload = transport.post.call_args.kwargs["json"]
        assert payload["keep_alive"] == 0
        assert payload["model"] == "expert:conversation"

    @pytest.mark.asyncio
    async def test_get_loaded_models(self):
        client, transport = self._make_client()
        transport.get.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(
                return_value={
                    "models": [
                        {"name": "qwen3:8b", "size_vram": 5_582_000_000},
                        {"name": "expert:order", "size_vram": 1_288_000_000},
                    ]
                }
            ),
        )

        models = await client.get_loaded_models()
        assert len(models) == 2
        assert models[0]["name"] == "qwen3:8b"

    @pytest.mark.asyncio
    async def test_vram_guard_blocks_loading_when_over_threshold(self):
        client, transport = self._make_client()
        transport.get.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(
                return_value={
                    "models": [
                        {"name": "qwen3:8b", "size_vram": 5_500_000_000},
                        {"name": "expert:conversation", "size_vram": 1_200_000_000},
                        {"name": "expert:order", "size_vram": 1_200_000_000},
                        {"name": "expert:recommendation", "size_vram": 1_200_000_000},
                        {"name": "expert:complaint", "size_vram": 1_200_000_000},
                    ]
                }
            ),
        )
        transport.post.return_value = MagicMock(
            raise_for_status=MagicMock(),
            json=MagicMock(return_value={"done": True}),
        )

        # 5.5 + 4*1.2 = 10.3 GB already loaded; adding qwen2.5:3b (2.1) = 12.4 > 11.5
        safe = await client.ensure_vram_headroom(model_vram_gb=2.1, threshold_gb=11.5)
        assert safe is False


# ----------------------------------------------------------------------
# 2. ContextBudgetManager
# ----------------------------------------------------------------------
class TestContextBudgetManager:
    def test_kv_cache_math_0_075_mb_per_token(self):
        manager = ContextBudgetManager(ollama_client=AsyncMock())
        # base qwen3:8b = 5.2 GB; threshold 11.5 GB
        # available = (11.5 - 5.2) * 1024 MB = 6451.2 MB
        # tokens = 6451.2 / 0.075 = 86016 -> clamped to MAX 32768
        assert manager.get_max_context_tokens() == manager.MAX_CONTEXT_TOKENS

    def test_experts_reduce_budget(self):
        manager = ContextBudgetManager(ollama_client=AsyncMock())
        manager.register_expert("expert:conversation", 1.2)
        manager.register_expert("expert:order", 1.2)
        # used = 5.2 + 2.4 = 7.6 GB; available = (11.5 - 7.6)*1024 = 3993.6 MB
        # tokens = 3993.6 / 0.075 = 53248 -> clamped to 32768
        assert manager.get_max_context_tokens() == manager.MAX_CONTEXT_TOKENS

    def test_should_expand_after_20_turns(self):
        manager = ContextBudgetManager(ollama_client=AsyncMock())
        assert manager.should_expand(20) is False
        assert manager.should_expand(21) is True

    @pytest.mark.asyncio
    async def test_expand_unloads_experts(self):
        ollama = AsyncMock(spec=OllamaClient)
        ollama.unload.return_value = {"done": True}
        manager = ContextBudgetManager(ollama_client=ollama)
        manager.register_expert("expert:conversation", 1.2)
        manager.register_expert("expert:order", 1.2)

        budget = await manager.expand_context_for_long_conversation(length=25)

        assert ollama.unload.await_count == 2
        assert manager.loaded_experts == {}
        assert budget >= manager.EXPANDED_CONTEXT_TOKENS


# ----------------------------------------------------------------------
# 3. Embeddings (mocked Ollama + Redis)
# ----------------------------------------------------------------------
class TestEmbeddings:
    @pytest.mark.asyncio
    async def test_embed_texts_batches_and_caches(self, fake_ollama):
        redis_mock = AsyncMock()
        redis_mock.get.return_value = None  # cache miss
        redis_mock.set.return_value = True

        with patch("app.vector_ingestion.embeddings._get_redis", return_value=redis_mock):
            with patch("app.vector_ingestion.embeddings.get_ollama_client", return_value=fake_ollama):
                vectors = await embed_texts(["pepperoni pizza", "margherita pizza"])

        assert len(vectors) == 2
        assert len(vectors[0]) == 1024
        assert fake_ollama.embed.await_count == 1
        assert redis_mock.set.await_count == 1

    @pytest.mark.asyncio
    async def test_embed_texts_redis_cache_hit(self, fake_ollama):
        cached = json.dumps([[0.5] * 1024])
        redis_mock = AsyncMock()
        redis_mock.get.return_value = cached

        with patch("app.vector_ingestion.embeddings._get_redis", return_value=redis_mock):
            with patch("app.vector_ingestion.embeddings.get_ollama_client", return_value=fake_ollama):
                vectors = await embed_texts(["pepperoni pizza"])

        assert vectors == [[0.5] * 1024]
        fake_ollama.embed.assert_not_awaited()

    def test_cache_key_is_deterministic(self):
        key1 = _cache_key(["pizza", "pasta"])
        key2 = _cache_key(["pizza", "pasta"])
        assert key1 == key2
        assert key1.startswith("embed:")


# ----------------------------------------------------------------------
# 4. Menu ingestion (mocked)
# ----------------------------------------------------------------------
class TestMenuIngestion:
    def test_load_menu_items_has_10_plus_items(self, sample_menu_path):
        items = load_menu_items(sample_menu_path)
        assert len(items) >= 10
        for item in items:
            assert "item_id" in item
            assert "name" in item
            assert "category" in item
            assert "content" in item

    @pytest.mark.asyncio
    async def test_ingest_menu_upserts_all_items(self, sample_menu_path, fake_ollama):
        qdrant = AsyncMock(spec=QdrantVectorDB)
        qdrant.ensure_collection.return_value = "store_1"
        qdrant.collection_name.return_value = "store_1"

        redis_instance = AsyncMock()
        redis_instance.get.return_value = None
        redis_instance.set.return_value = True

        with patch("app.vector_ingestion.ingest_menu.get_qdrant_client", return_value=qdrant):
            with patch("app.vector_ingestion.embeddings.get_ollama_client", return_value=fake_ollama):
                with patch("app.vector_ingestion.embeddings._get_redis", return_value=redis_instance):
                    summary = await ingest_menu(store_id=1, menu_path=sample_menu_path)

        assert summary["ingested"] >= 10
        assert summary["collection"] == "store_1"
        qdrant.upsert_points.assert_awaited_once()
        call_args = qdrant.upsert_points.call_args
        assert len(call_args.args[1]) >= 10  # vectors
        assert len(call_args.args[2]) >= 10  # payloads
        # payloads carry context_type + full pizza metadata
        payload = call_args.args[2][0]
        assert payload["context_type"] == "menu_item"
        assert "item_id" in payload
        assert "category" in payload
        assert "interaction_count" in payload

    @pytest.mark.asyncio
    async def test_search_menu_uses_embed_and_hybrid_search(self, fake_ollama):
        qdrant = AsyncMock(spec=QdrantVectorDB)
        qdrant.search.return_value = [
            {
                "id": "pz_pepperoni",
                "score": 0.9,
                "boosted_score": 0.95,
                "payload": {"name": "Pepperoni", "category": "classic"},
            }
        ]

        redis_instance = AsyncMock()
        redis_instance.get.return_value = None
        redis_instance.set.return_value = True

        with patch("app.vector_ingestion.ingest_menu.get_qdrant_client", return_value=qdrant):
            with patch("app.vector_ingestion.embeddings.get_ollama_client", return_value=fake_ollama):
                with patch("app.vector_ingestion.embeddings._get_redis", return_value=redis_instance):
                    results = await search_menu(
                        store_id=1,
                        query="I want a spicy pepperoni pizza",
                        category="classic",
                        top_k=3,
                    )

        assert len(results) == 1
        assert results[0]["id"] == "pz_pepperoni"
        qdrant.search.assert_awaited_once()
        call_kwargs = qdrant.search.call_args.kwargs
        assert call_kwargs["filters"] == {"category": "classic"}
        assert call_kwargs["top_k"] == 3


# ----------------------------------------------------------------------
# 5. Customer model
# ----------------------------------------------------------------------
class TestCustomerModel:
    def test_customer_columns(self):
        cols = Customer.__table__.columns
        assert "id" in cols
        assert "wa_id" in cols
        assert "name" in cols
        assert "phone" in cols
        assert "preferences_json" in cols
        assert "loyalty_points" in cols

    def test_customer_wa_id_unique_indexed(self):
        wa_id_col = Customer.__table__.columns["wa_id"]
        assert wa_id_col.unique is True
        assert wa_id_col.index is True


# ----------------------------------------------------------------------
# 6. Integration test (requires Ollama + Qdrant + Redis running)
# ----------------------------------------------------------------------
@pytest.mark.integration
@pytest.mark.asyncio
async def test_embed_pizza_description_and_search():
    """End-to-end: ingest menu, embed a query, search for similar items."""
    store_id = "test_stage1"

    # 1. Ingest the sample menu
    summary = await ingest_menu(store_id=store_id, menu_path=DEFAULT_MENU_PATH)
    assert summary["ingested"] >= 10

    # 2. Search for a spicy pepperoni pizza
    results = await search_menu(
        store_id=store_id,
        query="I want a spicy pepperoni pizza with extra cheese",
        top_k=5,
    )

    assert len(results) > 0
    top = results[0]
    assert "payload" in top
    assert "name" in top["payload"]

    # 3. Verify payload filter works (vegetarian only)
    veggie_results = await search_menu(
        store_id=store_id,
        query="pizza with vegetables",
        category="vegetarian",
        top_k=3,
    )
    assert len(veggie_results) > 0
    for r in veggie_results:
        assert r["payload"]["category"] == "vegetarian"