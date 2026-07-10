"""
Event trigger — called once per tick (Step 4 of the cycle).

Responsibilities:
- Loop over all enabled event types with their individual probabilities
- Respect the max concurrent events limit
- For each fired event, pick a valid target
- Delegate to effects.py
"""

import random
from typing import Optional

from sqlmodel import Session

from app.config.settings import settings
from app.domain.entities.event import Event
from app.domain.enums import EventType
from app.events.definitions import EVENT_REGISTRY
from app.events.effects import apply_event
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.product_repo import ProductRepository
from app.persistence.repositories.product_category_repo import ProductCategoryRepository
from app.simulation.randomizer import should_trigger_event_type


# Maps each EventType to the settings fields that control it.
_EVENT_CONFIG: dict[EventType, tuple[bool, float]] = {}


def _get_event_config() -> dict[EventType, tuple[bool, float]]:
    """
    Build the per-event (enabled, probability) map from settings.
    Evaluated at call time so runtime config updates are respected.
    """
    return {
        EventType.PRODUCT_INFLATION: (
            settings.event_product_inflation_enabled,
            settings.event_product_inflation_probability,
        ),
        EventType.CATEGORY_INFLATION: (
            settings.event_category_inflation_enabled,
            settings.event_category_inflation_probability,
        ),
        EventType.PRODUCT_STOCK_DROP: (
            settings.event_product_stock_drop_enabled,
            settings.event_product_stock_drop_probability,
        ),
        EventType.CATEGORY_STOCK_DROP: (
            settings.event_category_stock_drop_enabled,
            settings.event_category_stock_drop_probability,
        ),
        EventType.PRODUCT_EMBARGO: (
            settings.event_product_embargo_enabled,
            settings.event_product_embargo_probability,
        ),
        EventType.CATEGORY_EMBARGO: (
            settings.event_category_embargo_enabled,
            settings.event_category_embargo_probability,
        ),
        EventType.PRODUCT_UNAVAILABILITY: (
            settings.event_product_unavailability_enabled,
            settings.event_product_unavailability_probability,
        ),
    }


def trigger_events(
    session: Session,
    tick_number: int,
    active_events: list[Event],
    run_id: Optional[int] = None,
) -> int:
    """
    Attempt to trigger events this tick based on per-type probabilities.

    - Each enabled event type is independently rolled.
    - The total number of events triggered this tick is capped at max_concurrent_events
      minus the number already ongoing.
    - Returns the number of new events triggered.
    """
    ongoing_active = [e for e in active_events if e.is_active]
    slots_available = settings.max_concurrent_events - len(ongoing_active)
    if slots_available <= 0:
        return 0

    event_config = _get_event_config()

    # Collect all event types that fire this tick (shuffled to avoid ordering bias)
    fired_types: list[EventType] = []
    for event_type, (enabled, probability) in event_config.items():
        if enabled and should_trigger_event_type(probability):
            fired_types.append(event_type)

    if not fired_types:
        return 0

    # Shuffle and cap to available slots
    random.shuffle(fired_types)
    fired_types = fired_types[:slots_available]

    triggered = 0
    for event_type in fired_types:
        target_id = _pick_target(session, event_type)
        if target_id is None:
            continue
        apply_event(session, event_type, target_id, tick_number, run_id=run_id)
        triggered += 1

    return triggered


def _pick_target(session: Session, event_type: EventType) -> Optional[int]:
    """
    Pick a random valid target (product_id or category_id)
    based on what the event targets.
    """
    definition = EVENT_REGISTRY[event_type]

    if definition.targets == "product":
        products = ProductRepository(session).get_all(active_only=True)
        if not products:
            return None
        return random.choice(products).id

    if definition.targets == "category":
        categories = ProductCategoryRepository(session).get_all()
        active = [c for c in categories if c.is_active]
        if not active:
            return None
        return random.choice(active).id

    return None
