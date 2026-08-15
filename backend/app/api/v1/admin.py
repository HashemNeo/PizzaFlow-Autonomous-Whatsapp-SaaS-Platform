"""Admin API router for the Pizza Flow control center.

Provides endpoints for:
- Overview KPIs + VRAM monitor
- Kitchen view (branch load, ingredient stock, prep queue)
- Driver management (availability, assignment)
- AI Brain (vector DB stats, menu CRUD, FAQ CRUD, prompt playground,
  model status, voice parser test)
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field

from app.core.config import get_settings
from app.core.context_manager import get_context_manager
from app.core.ollama_client import get_ollama_client
from app.core.vector_db import get_qdrant_client
from app.services import branch_service
from app.services.socket_service import emit_order_update

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/admin", tags=["admin"])

# Path to the sample menu JSON
MENU_PATH = Path(__file__).resolve().parents[3] / "data" / "sample_pizza_menu.json"


# ----------------------------------------------------------------------
# Pydantic request models
# ----------------------------------------------------------------------
class MenuItemCreate(BaseModel):
    """Payload for creating a menu item."""
    name: str
    category: str = "classic"
    price: float
    ingredients: list[str] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)
    spice_level: str = "mild"
    is_vegetarian: bool = False
    is_available: bool = True
    content: str = ""


class MenuItemUpdate(BaseModel):
    """Payload for updating a menu item."""
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    ingredients: Optional[list[str]] = None
    allergens: Optional[list[str]] = None
    spice_level: Optional[str] = None
    is_vegetarian: Optional[bool] = None
    is_available: Optional[bool] = None
    content: Optional[str] = None


class FAQCreate(BaseModel):
    """Payload for creating an FAQ."""
    question: str
    answer: str
    category: str = "general"


class FAQUpdate(BaseModel):
    """Payload for updating an FAQ."""
    question: Optional[str] = None
    answer: Optional[str] = None
    category: Optional[str] = None


class PromptTestRequest(BaseModel):
    """Payload for testing a prompt through the router."""
    message: str
    customer_context: dict[str, Any] = Field(default_factory=dict)


class DriverAssignRequest(BaseModel):
    """Payload for assigning a driver to an order."""
    order_id: str


# ----------------------------------------------------------------------
# Menu helpers
# ----------------------------------------------------------------------
def _load_menu() -> dict[str, Any]:
    """Load the menu JSON file."""
    if not MENU_PATH.exists():
        raise HTTPException(status_code=500, detail="Menu file not found")
    return json.loads(MENU_PATH.read_text(encoding="utf-8"))


def _save_menu(data: dict[str, Any]) -> None:
    """Save the menu JSON file."""
    data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    MENU_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


async def _reindex_menu() -> dict[str, Any]:
    """Re-index the menu into Qdrant."""
    from app.vector_ingestion.ingest_menu import ingest_menu
    return await ingest_menu(store_id="1", menu_path=MENU_PATH)


# ----------------------------------------------------------------------
# Overview
# ----------------------------------------------------------------------
@router.get("/overview")
async def get_overview() -> dict[str, Any]:
    """Return admin overview KPIs and VRAM monitor data."""
    ollama = await get_ollama_client()
    context_mgr = await get_context_manager()

    # VRAM usage
    try:
        loaded_models = await ollama.get_loaded_models()
        vram_used_gb = await ollama.loaded_vram_gb()
    except Exception:
        loaded_models = []
        vram_used_gb = 0.0

    # Context window
    context_tokens = context_mgr.get_max_context_tokens()

    # Sample KPIs (in production these come from the DB)
    return {
        "revenue_today": 1247.50,
        "active_orders": 8,
        "csat_score": 4.6,
        "ai_response_time_ms": 850,
        "vram": {
            "total_gb": settings.VRAM_TOTAL_GB,
            "used_gb": round(vram_used_gb, 2),
            "safe_threshold_gb": settings.VRAM_SAFE_THRESHOLD_GB,
            "usage_percent": round(
                (vram_used_gb / settings.VRAM_TOTAL_GB) * 100, 1
            ),
            "loaded_models": [
                {
                    "name": m.get("name", ""),
                    "size_vram_gb": round(
                        (m.get("size_vram") or m.get("size") or 0) / (1024**3), 2
                    ),
                    "expires_at": m.get("expires_at"),
                }
                for m in loaded_models
            ],
        },
        "context_window": {
            "current_tokens": context_tokens,
            "max_tokens": settings.MAX_CONTEXT_TOKENS,
            "default_tokens": settings.DEFAULT_CONTEXT_TOKENS,
            "expanded_tokens": settings.CONTEXT_EXPANDED_TOKENS,
            "kv_cache_mb_per_token": settings.KV_CACHE_MB_PER_TOKEN,
        },
        "timestamp": time.time(),
    }


# ----------------------------------------------------------------------
# Kitchen
# ----------------------------------------------------------------------
@router.get("/kitchen")
async def get_kitchen() -> dict[str, Any]:
    """Return per-branch kitchen load, ingredient stock, prep queue."""
    branches = await branch_service.get_branches()
    return {
        "branches": [
            {
                "branch_id": b.branch_id,
                "name": b.name,
                "current_load": b.current_load,
                "ingredient_stock": b.ingredient_stock,
                "prep_queue_depth": b.prep_queue_depth,
                "driver_count": b.driver_count,
                "specialties": b.specialties,
            }
            for b in branches
        ],
        "timestamp": time.time(),
    }


@router.get("/kitchen/{branch_id}")
async def get_kitchen_branch(branch_id: str) -> dict[str, Any]:
    """Return kitchen data for a single branch."""
    branch = await branch_service.get_branch(branch_id)
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    return {
        "branch_id": branch.branch_id,
        "name": branch.name,
        "current_load": branch.current_load,
        "ingredient_stock": branch.ingredient_stock,
        "prep_queue_depth": branch.prep_queue_depth,
        "driver_count": branch.driver_count,
        "specialties": branch.specialties,
    }


# ----------------------------------------------------------------------
# Drivers
# ----------------------------------------------------------------------
@router.get("/drivers")
async def get_drivers() -> dict[str, Any]:
    """Return all drivers with location, availability, rating."""
    drivers = await branch_service.get_drivers()
    return {
        "drivers": [
            {
                "driver_id": d.driver_id,
                "name": d.name,
                "phone": d.phone,
                "lat": d.lat,
                "lon": d.lon,
                "available": d.available,
                "rating": d.rating,
                "assigned_order": d.assigned_order,
                "branch_id": d.branch_id,
            }
            for d in drivers
        ],
        "timestamp": time.time(),
    }


@router.patch("/drivers/{driver_id}/availability")
async def patch_driver_availability(driver_id: str) -> dict[str, Any]:
    """Toggle a driver's availability."""
    driver = await branch_service.toggle_driver_availability(driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    return {
        "driver_id": driver.driver_id,
        "name": driver.name,
        "available": driver.available,
        "assigned_order": driver.assigned_order,
    }


@router.post("/drivers/{driver_id}/assign")
async def assign_driver_to_order(
    driver_id: str, request: DriverAssignRequest
) -> dict[str, Any]:
    """Assign a driver to an order."""
    try:
        driver = await branch_service.assign_driver(driver_id, request.order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    return {
        "driver_id": driver.driver_id,
        "name": driver.name,
        "available": driver.available,
        "assigned_order": driver.assigned_order,
    }


# ----------------------------------------------------------------------
# AI Brain: Vector DB stats
# ----------------------------------------------------------------------
@router.get("/ai/vector-stats")
async def get_vector_stats() -> dict[str, Any]:
    """Return Qdrant vector DB stats: doc count, last sync."""
    qdrant = get_qdrant_client()
    collection = qdrant.collection_name("1")

    try:
        info = await qdrant.client.get_collection(collection_name=collection)
        doc_count = info.points_count or 0
    except Exception:
        doc_count = 0

    return {
        "collection": collection,
        "doc_count": doc_count,
        "vector_size": settings.QDRANT_VECTOR_SIZE,
        "distance": settings.QDRANT_DISTANCE,
        "last_sync": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "embedding_model": settings.OLLAMA_EMBEDDING_MODEL,
    }


# ----------------------------------------------------------------------
# AI Brain: Menu editor (CRUD with live vector re-index)
# ----------------------------------------------------------------------
@router.get("/ai/menu")
async def get_menu() -> dict[str, Any]:
    """Return all menu items."""
    data = _load_menu()
    return {
        "items": data.get("items", []),
        "updated_at": data.get("updated_at", ""),
    }


@router.post("/ai/menu")
async def create_menu_item(item: MenuItemCreate) -> dict[str, Any]:
    """Create a new menu item and re-index into Qdrant."""
    data = _load_menu()
    items = data.get("items", [])

    # Generate a unique item_id
    base_id = item.name.lower().replace(" ", "_").replace("-", "_")
    item_id = f"pz_{base_id}"
    counter = 1
    while any(i.get("item_id") == item_id for i in items):
        item_id = f"pz_{base_id}_{counter}"
        counter += 1

    new_item = {
        "item_id": item_id,
        "name": item.name,
        "category": item.category,
        "price": item.price,
        "ingredients": item.ingredients,
        "allergens": item.allergens,
        "spice_level": item.spice_level,
        "is_vegetarian": item.is_vegetarian,
        "is_available": item.is_available,
        "content": item.content or f"A delicious {item.name} pizza.",
    }
    items.append(new_item)
    _save_menu(data)

    # Re-index into Qdrant
    try:
        summary = await _reindex_menu()
    except Exception as e:
        logger.warning("Menu re-index failed: %s", e)
        summary = {"error": str(e)}

    return {"item": new_item, "reindex": summary}


@router.put("/ai/menu/{item_id}")
async def update_menu_item(item_id: str, item: MenuItemUpdate) -> dict[str, Any]:
    """Update a menu item and re-index into Qdrant."""
    data = _load_menu()
    items = data.get("items", [])

    found = None
    for i in items:
        if i.get("item_id") == item_id:
            found = i
            break

    if not found:
        raise HTTPException(status_code=404, detail="Menu item not found")

    update_data = item.model_dump(exclude_none=True)
    for key, value in update_data.items():
        found[key] = value

    _save_menu(data)

    # Re-index into Qdrant
    try:
        summary = await _reindex_menu()
    except Exception as e:
        logger.warning("Menu re-index failed: %s", e)
        summary = {"error": str(e)}

    return {"item": found, "reindex": summary}


@router.delete("/ai/menu/{item_id}")
async def delete_menu_item(item_id: str) -> dict[str, Any]:
    """Delete a menu item and re-index into Qdrant."""
    data = _load_menu()
    items = data.get("items", [])

    new_items = [i for i in items if i.get("item_id") != item_id]
    if len(new_items) == len(items):
        raise HTTPException(status_code=404, detail="Menu item not found")

    data["items"] = new_items
    _save_menu(data)

    # Re-index into Qdrant
    try:
        summary = await _reindex_menu()
    except Exception as e:
        logger.warning("Menu re-index failed: %s", e)
        summary = {"error": str(e)}

    return {"deleted": item_id, "reindex": summary}


@router.post("/ai/menu/reindex")
async def reindex_menu() -> dict[str, Any]:
    """Manually trigger a full menu re-index."""
    try:
        summary = await _reindex_menu()
        return {"reindex": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Re-index failed: {e}")


# ----------------------------------------------------------------------
# AI Brain: FAQ editor
# ----------------------------------------------------------------------
@router.get("/ai/faq")
async def get_faqs() -> dict[str, Any]:
    """Return all FAQs."""
    faqs = await branch_service.get_faqs()
    return {
        "faqs": [
            {
                "faq_id": f.faq_id,
                "question": f.question,
                "answer": f.answer,
                "category": f.category,
                "updated_at": f.updated_at,
            }
            for f in faqs
        ]
    }


@router.post("/ai/faq")
async def create_faq(faq: FAQCreate) -> dict[str, Any]:
    """Create a new FAQ."""
    new_faq = await branch_service.create_faq(
        question=faq.question,
        answer=faq.answer,
        category=faq.category,
    )
    return {
        "faq_id": new_faq.faq_id,
        "question": new_faq.question,
        "answer": new_faq.answer,
        "category": new_faq.category,
    }


@router.put("/ai/faq/{faq_id}")
async def update_faq(faq_id: str, faq: FAQUpdate) -> dict[str, Any]:
    """Update an existing FAQ."""
    updated = await branch_service.update_faq(
        faq_id=faq_id,
        question=faq.question,
        answer=faq.answer,
        category=faq.category,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="FAQ not found")
    return {
        "faq_id": updated.faq_id,
        "question": updated.question,
        "answer": updated.answer,
        "category": updated.category,
    }


@router.delete("/ai/faq/{faq_id}")
async def delete_faq(faq_id: str) -> dict[str, Any]:
    """Delete an FAQ."""
    deleted = await branch_service.delete_faq(faq_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="FAQ not found")
    return {"deleted": faq_id}


# ----------------------------------------------------------------------
# AI Brain: Prompt test playground
# ----------------------------------------------------------------------
@router.post("/ai/test-prompt")
async def test_prompt(request: PromptTestRequest) -> dict[str, Any]:
    """Send a test message through the MoE router and return the output."""
    from app.moe.router import intent_router

    try:
        result = await intent_router(
            message=request.message,
            customer_context=request.customer_context,
        )
        return {
            "input": request.message,
            "output": {
                "intent": result.intent,
                "confidence": result.confidence,
                "required_expert": result.required_expert,
                "human_handoff": result.human_handoff,
            },
            "timestamp": time.time(),
        }
    except Exception as e:
        logger.error("Prompt test failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Router error: {e}")


# ----------------------------------------------------------------------
# AI Brain: Model status (VRAM + context window)
# ----------------------------------------------------------------------
@router.get("/ai/models")
async def get_model_status() -> dict[str, Any]:
    """Return loaded Ollama models, VRAM usage, and context window."""
    ollama = await get_ollama_client()
    context_mgr = await get_context_manager()

    try:
        loaded_models = await ollama.get_loaded_models()
        vram_used_gb = await ollama.loaded_vram_gb()
    except Exception:
        loaded_models = []
        vram_used_gb = 0.0

    context_tokens = context_mgr.get_max_context_tokens()

    return {
        "models": [
            {
                "name": m.get("name", ""),
                "size_vram_gb": round(
                    (m.get("size_vram") or m.get("size") or 0) / (1024**3), 2
                ),
                "expires_at": m.get("expires_at"),
                "details": m.get("details", {}),
            }
            for m in loaded_models
        ],
        "vram": {
            "total_gb": settings.VRAM_TOTAL_GB,
            "used_gb": round(vram_used_gb, 2),
            "safe_threshold_gb": settings.VRAM_SAFE_THRESHOLD_GB,
            "usage_percent": round(
                (vram_used_gb / settings.VRAM_TOTAL_GB) * 100, 1
            ),
        },
        "context_window": {
            "current_tokens": context_tokens,
            "max_tokens": settings.MAX_CONTEXT_TOKENS,
            "default_tokens": settings.DEFAULT_CONTEXT_TOKENS,
            "expanded_tokens": settings.CONTEXT_EXPANDED_TOKENS,
            "kv_cache_mb_per_token": settings.KV_CACHE_MB_PER_TOKEN,
        },
        "timestamp": time.time(),
    }


# ----------------------------------------------------------------------
# AI Brain: Voice parser test
# ----------------------------------------------------------------------
@router.post("/ai/test-voice")
async def test_voice_parser(
    file: UploadFile = File(...),
    raw_transcript: str = Form(default=""),
) -> dict[str, Any]:
    """Test the voice parser with an uploaded audio file.

    In production this would:
    1. Download the audio from WhatsApp
    2. Run Whisper transcription
    3. Pass the raw transcript through the voice parser expert

    For the demo, it accepts an optional raw_transcript form field
    and runs it through the voice parser expert.
    """
    from app.moe.ollama_controller import OllamaController

    # If no raw transcript provided, use a sample
    if not raw_transcript:
        raw_transcript = (
            "um i want uh three large pepperoni pizzas and ah "
            "two garlic breads please you know"
        )

    controller = OllamaController()
    try:
        result = await controller.parse_voice(raw_transcript)
        return {
            "raw_transcript": raw_transcript,
            "cleaned_text": result.cleaned_text,
            "corrections": result.corrections,
            "confidence": result.confidence,
            "file_name": file.filename,
            "file_size": file.size,
        }
    except Exception as e:
        logger.error("Voice parser test failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Voice parser error: {e}")