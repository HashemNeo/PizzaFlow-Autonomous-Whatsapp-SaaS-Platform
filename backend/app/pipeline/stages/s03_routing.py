"""Stage 03: Routing - Extract address, geocode, and allocate branch.

Process: Extract address from order, geocode coordinates, 
         query delivery zone vectors, allocate branch with lowest ETA
Output: branch_id, delivery_coordinates, eta
"""

from __future__ import annotations

import asyncio
import logging
import json
from typing import Any, Dict, Optional

from typing import Union

from app.core.vector_db import get_qdrant_client, qdrant_models
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class RoutingResult(BaseModel):
    """Result from routing stage."""
    branch_id: str = Field(default="main", description="Allocated branch ID")
    delivery_lat: float = Field(default=0.0, description="Delivery latitude")
    delivery_lon: float = Field(default=0.0, description="Delivery longitude")
    eta_minutes: int = Field(default=0, description="Estimated time of arrival in minutes")
    distance_km: float = Field(default=0.0, description="Distance to branch in km")
    load_penalty: float = Field(default=0.0, description="Branch load penalty")
    address_text: str = Field(default="", description="Parsed delivery address")
    zone_score: float = Field(default=0.0, description="Geographic zone match score")


async def extract_address(
    text: str,
) -> Optional[dict]:
    """Extract delivery address from text using LLM.
    
    In production, this would use a dedicated address extraction model.
    For now, uses pattern matching.
    """
    # Simple address extraction - in production would use NER
    import re
    
    # Look for common address patterns
    address_patterns = [
        r"at\s+([A-Za-z0-9\s,\.#-]+?)(?:\.|,|$)",
        r"deliver\s+to\s+([A-Za-z0-9\s,\.#-]+?)(?:\.|,|$)",
        r"to\s+([A-Za-z0-9\s,\.#-]+?)(?:\.|,|$)",
    ]
    
    for pattern in address_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return {"address": match.group(1).strip()}
    
    # Try to find location-related phrases
    if "address" in text.lower() or "location" in text.lower():
        return {"address": text}
    
    return None


async def geocode_address(
    address: str,
) -> Optional[dict]:
    """Geocode address to coordinates.
    
    In production, would use a geocoding service like HERE, Google Maps, etc.
    For now, returns placeholder coordinates.
    """
    # Placeholder - in production use actual geocoding API
    # Could use Qdrant vector search or integrate with Map API
    return {
        "lat": 30.0444,  # Cairo default
        "lon": 31.2357,
        "formatted_address": address,
    }


async def allocate_branch(
    lat: float,
    lon: float,
    order_complexity: str = "normal",
    time_of_day: str = "evening",
    store_id: str = "1",
) -> RoutingResult:
    """Allocate branch with lowest ETA using vector search.
    
    Process:
    1. Query delivery zone vectors for coordinate matching
    2. Calculate ETA = prep_time + (distance_km * 3min) + load_penalty
    3. Select branch with lowest ETA
    """
    from app.core.vector_db import get_qdrant_client
    
    qdrant = get_qdrant_client()
    
    # Embed the coordinates for zone search
    from app.vector_ingestion.embeddings import embed_text
    coord_query = f"delivery coordinates {lat}, {lon}"
    vector = await embed_text([coord_query])
    
    if not vector:
        # Fallback to default branch
        return RoutingResult(
            branch_id="main",
            delivery_lat=lat,
            delivery_lon=lon,
            eta_minutes=30,
            distance_km=5.0,
            load_penalty=0.0,
            address_text=f"({lat}, {lon})",
            zone_score=1.0,
        )
    
    # Search for nearby branches/zones
    try:
        results = await qdrant.search(
            store_id=store_id,
            vector=vector[0],
            filters={},
            top_k=5,
            boost_interaction_count=0.1,
        )
        
        best_branch = None
        best_eta = float("inf")
        
        for result in results:
            payload = result.get("payload", {})
            
            # Calculate distance (simplified haversine approximation)
            # In production, use proper geospatial calculation
            branch_lat = payload.get("lat", lat)
            branch_lon = payload.get("lon", lon)
            distance_km = abs(lat - branch_lat) * 111 + abs(lon - branch_lon) * 111 * abs(__import__('math').cos(math.radians(lat)))
            
            # Calculate load penalty from branch state
            current_load = payload.get("current_load", 1.0)
            driver_count = payload.get("driver_count", 1)
            ingredient_stock = payload.get("ingredient_stock", 1.0)
            
            load_penalty = (current_load / max(driver_count, 1)) * (2.0 / max(ingredient_stock, 0.1))
            
            # Calculate ETA: prep_time + (distance_km * 3min) + load_penalty
            prep_time = 15  # base prep time in minutes
            eta = prep_time + (distance_km * 3) + load_penalty
            
            if eta < best_eta:
                best_eta = eta
                best_branch = {
                    "branch_id": payload.get("branch_id", "main"),
                    "lat": branch_lat,
                    "lon": branch_lon,
                    "current_load": current_load,
                    "driver_count": driver_count,
                    "ingredient_stock": ingredient_stock,
                }
        
        if best_branch:
            return RoutingResult(
                branch_id=best_branch["branch_id"],
                delivery_lat=best_branch["lat"],
                delivery_lon=best_branch["lon"],
                eta_minutes=int(best_eta),
                distance_km=round(distance_km, 2),
                load_penalty=round(best_eta - prep_time - (distance_km * 3), 2),
                address_text=f"Branch {best_branch['branch_id']}",
                zone_score=results[0].get("score", 0.0) if results else 0.0,
            )
        
    except Exception as e:
        logger.error(f"Branch allocation error: {e}")
    
    # Fallback
    return RoutingResult(
        branch_id="main",
        delivery_lat=lat,
        delivery_lon=lon,
        eta_minutes=30,
        distance_km=5.0,
        load_penalty=0.0,
        address_text="Default branch",
        zone_score=0.0,
    )


async def handle_routing_stage(
    stage: str,
    items: list[str] = None,
    subtotal: float = None,
    warnings: list[str] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Handle the routing stage.
    
    Extracts address, geocodes, and allocates branch.
    """
    from app.pipeline.orchestrator import PipelineOrchestrator
    orchestrator = kwargs.get("orchestrator")
    wa_id = kwargs.get("wa_id", "")
    
    # Get delivery location - from location message or extract from text
    delivery_lat = kwargs.get("delivery_lat", 0.0)
    delivery_lon = kwargs.get("delivery_lon", 0.0)
    location_name = kwargs.get("location_name", "")
    
    # If we have location coordinates, use them
    if delivery_lat == 0.0 and delivery_lon == 0.0:
        # Try to extract from kwargs or location_name
        if location_name:
            # Geocode the location name
            geocoded = await geocode_address(location_name)
            delivery_lat = geocoded.get("lat", 0.0)
            delivery_lon = geocoded.get("lon", 0.0)
    
    # Allocate branch
    order_complexity = kwargs.get("order_complexity", "normal")
    time_of_day = kwargs.get("time_of_day", "evening")
    store_id = kwargs.get("store_id", "1")
    
    result = await allocate_branch(
        lat=delivery_lat,
        lon=delivery_lon,
        order_complexity=order_complexity,
        time_of_day=time_of_day,
        store_id=store_id,
    )
    
    # Prepare next stage data
    next_data = {
        "branch_id": result.branch_id,
        "delivery_lat": result.delivery_lat,
        "delivery_lon": result.delivery_lon,
        "eta_minutes": result.eta_minutes,
        "distance_km": result.distance_km,
        "address_text": result.address_text,
    }
    
    # Update conversation state to confirmation
    if orchestrator:
        await orchestrator._set_current_stage(wa_id, STAGE_CONFIRMATION)
    
    return {
        "next_stage": STAGE_CONFIRMATION,
        "routing_result": result,
        **next_data,
    }