"""Menu ingestion pipeline: embed pizza items and upsert into Qdrant.

Usage:
    python -m app.vector_ingestion.ingest_menu --store 1 --menu data/sample_pizza_menu.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from pathlib import Path
from typing import Any

from app.core.config import get_settings
from app.core.vector_db import get_qdrant_client
from app.vector_ingestion.embeddings import embed_texts

logger = logging.getLogger(__name__)

settings = get_settings()

DEFAULT_MENU_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "sample_pizza_menu.json"
)


def load_menu_items(menu_path: str | Path) -> list[dict[str, Any]]:
    """Load and validate a pizza menu JSON file.

    Expected shape: ``{"items": [ {item...}, ... ]}`` where each item
    contains at least ``item_id``, ``name``, ``category`` and ``content``.
    """
    path = Path(menu_path)
    if not path.exists():
        raise FileNotFoundError(f"Menu file not found: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) == 0:
        raise ValueError("Menu JSON must contain a non-empty 'items' array")

    for item in items:
        for required in ("item_id", "name", "category", "content"):
            if required not in item:
                raise ValueError(f"Menu item missing required field: {required}")
    return items


async def ingest_menu(
    store_id: str | int,
    menu_path: str | Path = DEFAULT_MENU_PATH,
) -> dict[str, Any]:
    """Embed every pizza item's ``content`` field and upsert into Qdrant.

    Args:
        store_id: Store identifier used for the ``store_{store_id}`` collection.
        menu_path: Path to the pizza menu JSON.

    Returns:
        Summary dict: ``{"store_id": ..., "ingested": N, "collection": "store_x"}``
    """
    qdrant = get_qdrant_client()
    items = load_menu_items(menu_path)
    contents = [item["content"] for item in items]

    logger.info("Embedding %d menu items with %s", len(items), settings.OLLAMA_EMBEDDING_MODEL)
    vectors = await embed_texts(contents)

    payloads = [
        {
            "context_type": "menu_item",
            "item_id": item["item_id"],
            "name": item["name"],
            "category": item["category"],
            "price": item.get("price"),
            "ingredients": item.get("ingredients", []),
            "allergens": item.get("allergens", []),
            "spice_level": item.get("spice_level", "mild"),
            "is_vegetarian": item.get("is_vegetarian", False),
            "is_available": item.get("is_available", True),
            "store_id": str(store_id),
            "branch_id": item.get("branch_id", "main"),
            "interaction_count": 0,
        }
        for item in items
    ]

    ids = [item["item_id"] for item in items]
    await qdrant.upsert_points(store_id, vectors, payloads, ids=ids)

    collection = qdrant.collection_name(store_id)
    logger.info("Ingested %d menu items into %s", len(items), collection)
    return {
        "store_id": str(store_id),
        "ingested": len(items),
        "collection": collection,
    }


async def search_menu(
    store_id: str | int,
    query: str,
    category: str | None = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Embed a query and search for the most similar pizza items.

    Args:
        store_id: Store identifier.
        query: Natural-language menu search query.
        category: Optional payload filter on ``category``.
        top_k: Number of results to return.

    Returns:
        List of search results with payload + (boosted) scores.
    """
    from app.vector_ingestion.embeddings import embed_text

    qdrant = get_qdrant_client()
    vector = await embed_text(query)

    filters: dict[str, Any] = {}
    if category:
        filters["category"] = category

    results = await qdrant.search(
        store_id=store_id,
        vector=vector,
        filters=filters,
        top_k=top_k,
        boost_interaction_count=0.1,
    )
    return results


def main() -> None:
    """CLI entry point for the menu ingestion script."""
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser(description="Ingest pizza menu into Qdrant")
    parser.add_argument("--store", type=str, required=True, help="Store ID (e.g. 1)")
    parser.add_argument("--menu", type=str, default=str(DEFAULT_MENU_PATH), help="Menu JSON path")
    args = parser.parse_args()

    summary = asyncio.run(ingest_menu(args.store, args.menu))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()