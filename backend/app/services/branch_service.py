"""Branch, kitchen, and driver management service for the admin panel.

Provides in-memory stores for branches, drivers, and FAQs seeded with
sample data. In production these would be backed by database tables.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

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
    prep_queue_depth: int = Field(default=0, description="Number of orders in prep queue")
    specialties: list[str] = Field(default_factory=list, description="Branch specialties")


class DriverInfo(BaseModel):
    """Information about a delivery driver."""
    driver_id: str = Field(description="Driver identifier")
    name: str = Field(description="Driver name")
    phone: str = Field(default="", description="Driver phone")
    lat: float = Field(description="Current latitude")
    lon: float = Field(description="Current longitude")
    available: bool = Field(default=True, description="Whether driver is available")
    rating: float = Field(default=5.0, ge=0.0, le=5.0, description="Driver rating 0-5")
    assigned_order: Optional[str] = Field(default=None, description="Assigned order ID")
    branch_id: str = Field(default="main", description="Home branch")


class FAQItem(BaseModel):
    """FAQ entry for the AI knowledge base."""
    faq_id: str = Field(description="FAQ identifier")
    question: str = Field(description="FAQ question")
    answer: str = Field(description="FAQ answer")
    category: str = Field(default="general", description="FAQ category")
    updated_at: float = Field(default_factory=time.time, description="Last update timestamp")


# ----------------------------------------------------------------------
# In-memory stores (seeded with sample data)
# ----------------------------------------------------------------------
_branches: Dict[str, BranchInfo] = {
    "main": BranchInfo(
        branch_id="main",
        name="Main Branch - Downtown",
        lat=30.0444,
        lon=31.2357,
        current_load=0.45,
        driver_count=3,
        ingredient_stock=0.85,
        prep_queue_depth=4,
        specialties=["classic", "specialty"],
    ),
    "north": BranchInfo(
        branch_id="north",
        name="North Branch - Heliopolis",
        lat=30.1008,
        lon=31.3404,
        current_load=0.30,
        driver_count=2,
        ingredient_stock=0.72,
        prep_queue_depth=2,
        specialties=["vegetarian", "gourmet"],
    ),
    "west": BranchInfo(
        branch_id="west",
        name="West Branch - Giza",
        lat=30.0131,
        lon=31.2089,
        current_load=0.60,
        driver_count=2,
        ingredient_stock=0.58,
        prep_queue_depth=6,
        specialties=["classic", "specialty", "gourmet"],
    ),
}

_drivers: Dict[str, DriverInfo] = {
    "drv_001": DriverInfo(
        driver_id="drv_001",
        name="Ahmed M.",
        phone="+20 100 123 4567",
        lat=30.048,
        lon=31.24,
        available=True,
        rating=4.8,
        assigned_order="ord_1023",
        branch_id="main",
    ),
    "drv_002": DriverInfo(
        driver_id="drv_002",
        name="Sara K.",
        phone="+20 101 234 5678",
        lat=30.052,
        lon=31.25,
        available=True,
        rating=4.9,
        assigned_order=None,
        branch_id="main",
    ),
    "drv_003": DriverInfo(
        driver_id="drv_003",
        name="Mohamed A.",
        phone="+20 102 345 6789",
        lat=30.095,
        lon=31.335,
        available=False,
        rating=4.5,
        assigned_order="ord_1022",
        branch_id="north",
    ),
    "drv_004": DriverInfo(
        driver_id="drv_004",
        name="Lina R.",
        phone="+20 103 456 7890",
        lat=30.018,
        lon=31.215,
        available=True,
        rating=4.7,
        assigned_order=None,
        branch_id="west",
    ),
    "drv_005": DriverInfo(
        driver_id="drv_005",
        name="Omar H.",
        phone="+20 104 567 8901",
        lat=30.055,
        lon=31.245,
        available=True,
        rating=4.6,
        assigned_order=None,
        branch_id="main",
    ),
}

_faqs: Dict[str, FAQItem] = {
    "faq_001": FAQItem(
        faq_id="faq_001",
        question="What are your delivery hours?",
        answer="We deliver from 11:00 AM to 12:00 AM, 7 days a week.",
        category="delivery",
    ),
    "faq_002": FAQItem(
        faq_id="faq_002",
        question="Do you offer gluten-free options?",
        answer="Yes! We have gluten-free crust available for all our pizzas at a small additional cost.",
        category="menu",
    ),
    "faq_003": FAQItem(
        faq_id="faq_003",
        question="What is your delivery fee?",
        answer="Delivery is free for orders over $25. Otherwise, a $2.99 delivery fee applies.",
        category="delivery",
    ),
    "faq_004": FAQItem(
        faq_id="faq_004",
        question="Can I track my order in real-time?",
        answer="Yes! Once your order is confirmed, you'll receive a tracking link via WhatsApp to follow your driver in real-time.",
        category="tracking",
    ),
    "faq_005": FAQItem(
        faq_id="faq_005",
        question="Do you accept cash on delivery?",
        answer="Yes, we accept cash on delivery as well as all major credit cards and digital wallets.",
        category="payment",
    ),
}


# ----------------------------------------------------------------------
# Branch operations
# ----------------------------------------------------------------------
async def get_branches() -> list[BranchInfo]:
    """Return all branches."""
    return list(_branches.values())


async def get_branch(branch_id: str) -> Optional[BranchInfo]:
    """Return a single branch by ID."""
    return _branches.get(branch_id)


async def get_branch_load(branch_id: str) -> Optional[dict[str, Any]]:
    """Return load metrics for a branch."""
    branch = _branches.get(branch_id)
    if not branch:
        return None
    return {
        "branch_id": branch.branch_id,
        "name": branch.name,
        "current_load": branch.current_load,
        "ingredient_stock": branch.ingredient_stock,
        "prep_queue_depth": branch.prep_queue_depth,
        "driver_count": branch.driver_count,
    }


async def update_branch_load(
    branch_id: str,
    current_load: Optional[float] = None,
    ingredient_stock: Optional[float] = None,
    prep_queue_depth: Optional[int] = None,
) -> Optional[BranchInfo]:
    """Update branch load metrics."""
    branch = _branches.get(branch_id)
    if not branch:
        return None
    if current_load is not None:
        branch.current_load = max(0.0, min(1.0, current_load))
    if ingredient_stock is not None:
        branch.ingredient_stock = max(0.0, min(1.0, ingredient_stock))
    if prep_queue_depth is not None:
        branch.prep_queue_depth = max(0, prep_queue_depth)
    return branch


# ----------------------------------------------------------------------
# Driver operations
# ----------------------------------------------------------------------
async def get_drivers() -> list[DriverInfo]:
    """Return all drivers."""
    return list(_drivers.values())


async def get_driver(driver_id: str) -> Optional[DriverInfo]:
    """Return a single driver by ID."""
    return _drivers.get(driver_id)


async def toggle_driver_availability(driver_id: str) -> Optional[DriverInfo]:
    """Toggle a driver's availability status."""
    driver = _drivers.get(driver_id)
    if not driver:
        return None
    driver.available = not driver.available
    if not driver.available:
        driver.assigned_order = None
    logger.info("Driver %s availability toggled to %s", driver_id, driver.available)
    return driver


async def assign_driver(driver_id: str, order_id: str) -> Optional[DriverInfo]:
    """Assign a driver to an order."""
    driver = _drivers.get(driver_id)
    if not driver:
        return None
    if not driver.available:
        raise ValueError(f"Driver {driver_id} is not available")
    driver.assigned_order = order_id
    driver.available = False
    logger.info("Driver %s assigned to order %s", driver_id, order_id)
    return driver


# ----------------------------------------------------------------------
# FAQ operations
# ----------------------------------------------------------------------
async def get_faqs() -> list[FAQItem]:
    """Return all FAQs."""
    return list(_faqs.values())


async def get_faq(faq_id: str) -> Optional[FAQItem]:
    """Return a single FAQ by ID."""
    return _faqs.get(faq_id)


async def create_faq(question: str, answer: str, category: str = "general") -> FAQItem:
    """Create a new FAQ entry."""
    faq_id = f"faq_{int(time.time() * 1000)}"
    faq = FAQItem(
        faq_id=faq_id,
        question=question,
        answer=answer,
        category=category,
    )
    _faqs[faq_id] = faq
    logger.info("Created FAQ %s", faq_id)
    return faq


async def update_faq(
    faq_id: str,
    question: Optional[str] = None,
    answer: Optional[str] = None,
    category: Optional[str] = None,
) -> Optional[FAQItem]:
    """Update an existing FAQ entry."""
    faq = _faqs.get(faq_id)
    if not faq:
        return None
    if question is not None:
        faq.question = question
    if answer is not None:
        faq.answer = answer
    if category is not None:
        faq.category = category
    faq.updated_at = time.time()
    logger.info("Updated FAQ %s", faq_id)
    return faq


async def delete_faq(faq_id: str) -> bool:
    """Delete an FAQ entry."""
    if faq_id in _faqs:
        del _faqs[faq_id]
        logger.info("Deleted FAQ %s", faq_id)
        return True
    return False