"""Branch allocator for pizza delivery load balancing.

Input: delivery coordinates, order complexity, time-of-day
Output: Branch with lowest ETA calculation

Logic:
- Check branch table: current_load, driver_count, ingredient_stock
- Query delivery zone vectors for coordinate matching
- Calculate ETA = prep_time + (distance_km * 3min) + load_penalty
- Select branch with lowest ETA
"""

from __future__ import annotations

import asyncio
import logging
import math
from typing import Any, Dict, Optional, List

from app.core.vector_db import get_qdrant_client, qdrant_models
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


class BranchInfo(BaseModel):
    """Information about a delivery branch."""
    branch_id: str = Field(description="Branch identifier")
    name: str = Field(description="Branch name/location")
    lat: float = Field(description="Branch latitude")
    lon: float = Field(description="Branch longitude")
    current_load: float = Field(description="Current load factor 0.0-1.0")
    driver_count: int = Field(default=0, description="Number of active drivers")
    ingredient_stock: float = Field(default=1.0, description="Ingredient stock level 0.0-1.0")
specialties: list[str] = Field(default_factory=list, description="Branch specialties")


class AllocationResult(BaseModel):
    """Result from branch allocation."""
    branch_id: str = Field(description="Selected branch ID")
    branch_name: str = Field(description="Selected branch name")
    delivery_lat: float = Field(description="Delivery latitude")
    delivery_lon: float = Field(description="Delivery longitude")
    eta_minutes: int = Field(description="Estimated time of arrival")
    distance_km: float = Field(description="Distance to branch in km")
    load_penalty: float = Field(description="Calculated load penalty")
    alternative_branches: list[Dict[str, Any]] = Field(
        default_factory=list, description="Alternative branch options"
    )


async def calculate_eta(
    distance_km: float,
    prep_time: int = 15,
    load_penalty: float = 0.0,
) -> int:
    """Calculate estimated time of arrival.
    
    ETA = prep_time + (distance_km * 3min) + load_penalty
    
    Args:
        distance_km: Distance in kilometers
        prep_time: Base preparation time in minutes
        load_penalty: Additional time penalty for branch load
        
    Returns:
        ETA in minutes (rounded up)
    """
    eta = prep_time + (distance_km * 3) + load_penalty
    return math.ceil(eta)


async def compute_load_penalty(
    current_load: float,
    driver_count: int,
    ingredient_stock: float,
    order_complexity: str = "normal",
) -> float:
    """Calculate load penalty for a branch.
    
    load_penalty = (current_load / driver_count) * (base_factor / ingredient_stock)
    
    Complexity multipliers:
    - normal: 1.0
    - complex: 2.0
    - large: 1.5
    """
    complexity_multipliers = {
        "normal": 1.0,
        "complex": 2.0,
        "large": 1.5,
        "family": 1.8,
    }
    
    multiplier = complexity_multipliers.get(order_complexity, 1.0)
    
    # Avoid division by zero
    safe_driver_count = max(driver_count, 1)
    safe_ingredient_stock = max(ingredient_stock, 0.1)
    
    penalty = (current_load / safe_driver_count) * (2.0 / safe_ingredient_stock) * multiplier
    
    # Cap at reasonable maximum
    return min(penalty, 30.0)


async def find_nearby_branches(
    lat: float,
    lon: float,
    store_id: str = "1",
    top_k: int = 5,
) -> List[BranchInfo]:
    """Find branches near delivery coordinates using vector search.
    
    Process:
    1. Embed delivery coordinates
    2. Search Qdrant for branches in delivery zones
    3. Return branch info with payload data
    """
    qdrant = get_qdrant_client()
    
    # Embed the coordinates for zone search
    from app.vector_ingestion.embeddings import embed_text
    coord_query = f"delivery location {lat}, {lon}"
    vector = await embed_text([coord_query])
    
    if not vector:
        # Return default branch if no vector search available
        return [BranchInfo(
            branch_id="main",
            name="Main Branch",
            lat=30.0444,  # Cairo default
            lon=31.2357,
            current_load=0.5,
            driver_count=2,
            ingredient_stock=0.9,
        )]
    
    # Search for nearby branches/zones
    try:
        results = await qdrant.search(
            store_id=store_id,
            vector=vector[0],
            filters={},
            top_k=top_k,
            boost_interaction_count=0.1,
        )
        
        branches = []
        for result in results:
            payload = result.get("payload", {})
            
            branch = BranchInfo(
                branch_id=payload.get("branch_id", "unknown"),
                name=payload.get("branch_name", f"Branch {payload.get('branch_id', 'unknown')}"),
                lat=payload.get("lat", lat),
                lon=payload.get("lon", lon),
                current_load=payload.get("current_load", 0.5),
                driver_count=payload.get("driver_count", 1),
                ingredient_stock=payload.get("ingredient_stock", 1.0),
                specialties=payload.get("specialties", []),
            )
            branches.append(branch)
        
        return branches
        
    except Exception as e:
        logger.error(f"Branch search error: {e}")
        # Return default branch on error
        return [BranchInfo(
            branch_id="main",
            name="Main Branch",
            lat=30.0444,
            lon=31.2357,
            current_load=0.5,
            driver_count=2,
            ingredient_stock=0.9,
        )]


async def allocate_branch(
    delivery_lat: float,
    delivery_lon: float,
    order_complexity: str = "normal",
    time_of_day: str = "evening",
    store_id: str = "1",
) -> AllocationResult:
    """Allocate the best branch for delivery with load balancing.
    
    Process:
    1. Find nearby branches via vector search
    2. Calculate ETA for each branch
    3. Select branch with lowest ETA
    4. Return allocation result
    """
    # Step 1: Find nearby branches
    branches = await find_nearby_branches(
        delivery_lat, delivery_lon, store_id
    )
    
    if not branches:
        # Fallback to main branch
        return AllocationResult(
            branch_id="main",
            branch_name="Main Branch",
            delivery_lat=delivery_lat,
            delivery_lon=delivery_lon,
            eta_minutes=30,
            distance_km=5.0,
            load_penalty=0.0,
            alternative_branches=[],
        )
    
    # Step 2: Calculate ETA for each branch
    prep_time = 15  # base prep time
    
    best_branch = None
    best_eta = float("inf")
    alternatives = []
    
    for branch in branches:
        # Calculate distance (Haversine approximation)
        # Simplified: 1 degree ≈ 111 km
        lat_diff = abs(delivery_lat - branch.lat)
        lon_diff = abs(delivery_lon - branch.lon)
        # Account for latitude in longitude calculation
        lat_rad = math.radians(branch.lat)
        lon_km = 111 * lon_diff * abs(math.cos(lat_rad))
        distance_km = math.sqrt(lat_diff**2 * 111**2 + lon_km**2)
        
        # Calculate load penalty
        load_penalty = await compute_load_penalty(
            current_load=branch.current_load,
            driver_count=branch.driver_count,
            ingredient_stock=branch.ingredient_stock,
            order_complexity=order_complexity,
        )
        
        # Calculate ETA
        eta = await calculate_eta(
            distance_km=distance_km,
            prep_time=prep_time,
            load_penalty=load_penalty,
        )
        
        # Step 3: Select branch with lowest ETA
        if eta < best_eta:
            best_eta = eta
            best_branch = branch
        
        # Collect alternatives (within 5 minutes of best)
        if abs(eta - best_eta) <= 5 and branch.branch_id != best_branch.branch_id:
            alternatives.append({
                "branch_id": branch.branch_id,
                "branch_name": branch.name,
                "eta_minutes": eta,
                "distance_km": round(distance_km, 2),
                "load_penalty": round(load_penalty, 2),
            })
    
    # Step 4: Return result
    if best_branch:
        return AllocationResult(
            branch_id=best_branch.branch_id,
            branch_name=best_branch.name,
            delivery_lat=best_branch.lat,
            delivery_lon=best_branch.lon,
            eta_minutes=best_eta,
            distance_km=round(
                math.sqrt(
                    abs(delivery_lat - best_branch.lat)**2 * 111**2
                    + abs(delivery_lon - best_branch.lon)**2 
                    * 111**2 * abs(math.cos(math.radians(best_branch.lat)))
                ), 2
            ),
            load_penalty=round(
                await compute_load_penalty(
                    current_load=best_branch.current_load,
                    driver_count=best_branch.driver_count,
                    ingredient_stock=best_branch.ingredient_stock,
                    order_complexity=order_complexity,
                ), 2
            ),
            alternative_branches=alternatives[:3],  # Top 3 alternatives
        )
    
    # Fallback
    return AllocationResult(
        branch_id="main",
        branch_name="Main Branch",
        delivery_lat=delivery_lat,
        delivery_lon=delivery_lon,
        eta_minutes=30,
        distance_km=5.0,
        load_penalty=0.0,
        alternative_branches=[],
    )