"""
Event effects — one function per event type.

Each function:
- Applies the effect (modifies stock OR creates an ongoing EventModel)
- Persists the event record for traceability
- Returns the persisted Event domain object

Strategy pattern: the engine calls apply_event() and never touches the
individual functions directly. Adding a V2 event = add one function +
register it in EFFECT_HANDLERS.
"""

from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Session

from app.config.settings import settings
from app.domain.entities.event import Event
from app.domain.enums import EventType
from app.events.definitions import get_definition
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.product_repo import ProductRepository
from app.persistence.repositories.supplier_repo import SupplierRepository


# ---------------------------------------------------------------------------
# Ongoing events (inflation, embargo, unavailability)
# ---------------------------------------------------------------------------

def _create_ongoing_event(
    session: Session,
    event_type: EventType,
    target_id: int,
    effect_value: float,
    tick_number: int,
    duration_ticks: int | None = None,
    run_id: Optional[int] = None,
) -> Event:
    definition = get_definition(event_type)
    duration = duration_ticks if duration_ticks is not None else definition.default_duration
    event = Event(
        id=0,
        type=event_type,
        target_id=target_id,
        effect_value=effect_value,
        start_tick=tick_number,
        end_tick=tick_number + duration,
        is_active=True,
        created_at=utcnow(),
    )
    return EventRepository(session).save(event, run_id=run_id)


def apply_product_inflation(
    session: Session, product_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    from app.simulation.randomizer import inflation_factor
    return _create_ongoing_event(
        session, EventType.PRODUCT_INFLATION, product_id,
        effect_value=inflation_factor(),
        tick_number=tick_number,
        duration_ticks=settings.inflation_duration_ticks,
        run_id=run_id,
    )


def apply_category_inflation(
    session: Session, category_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    from app.simulation.randomizer import inflation_factor
    return _create_ongoing_event(
        session, EventType.CATEGORY_INFLATION, category_id,
        effect_value=inflation_factor(),
        tick_number=tick_number,
        duration_ticks=settings.inflation_duration_ticks,
        run_id=run_id,
    )


def apply_product_embargo(
    session: Session, product_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    return _create_ongoing_event(
        session, EventType.PRODUCT_EMBARGO, product_id,
        effect_value=1.0,  # No numeric effect — presence is the signal
        tick_number=tick_number,
        duration_ticks=settings.embargo_duration_ticks,
        run_id=run_id,
    )


def apply_category_embargo(
    session: Session, category_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    return _create_ongoing_event(
        session, EventType.CATEGORY_EMBARGO, category_id,
        effect_value=1.0,
        tick_number=tick_number,
        duration_ticks=settings.embargo_duration_ticks,
        run_id=run_id,
    )


def apply_product_unavailability(
    session: Session, product_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    return _create_ongoing_event(
        session, EventType.PRODUCT_UNAVAILABILITY, product_id,
        effect_value=1.0,
        tick_number=tick_number,
        duration_ticks=settings.unavailability_duration_ticks,
        run_id=run_id,
    )


# ---------------------------------------------------------------------------
# Immediate events (stock drops)
# ---------------------------------------------------------------------------

def apply_product_stock_drop(
    session: Session, product_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    """Reduce stock of a product across all suppliers that carry it."""
    from app.simulation.randomizer import stock_drop_rate
    rate = stock_drop_rate()

    supplier_repo = SupplierRepository(session)
    suppliers = supplier_repo.get_all(active_only=True)

    for supplier in suppliers:
        current = supplier.get_stock(product_id)
        if current > 0:
            new_qty = int(current * (1 - rate))
            supplier_repo.update_stock(supplier.id, product_id, new_qty)

    # Persist as a historical record (is_active=False — immediate, no duration)
    event = Event(
        id=0,
        type=EventType.PRODUCT_STOCK_DROP,
        target_id=product_id,
        effect_value=rate,
        start_tick=tick_number,
        end_tick=tick_number,  # Immediate
        is_active=False,
        created_at=utcnow(),
    )
    return EventRepository(session).save(event, run_id=run_id)


def apply_category_stock_drop(
    session: Session, category_id: int, tick_number: int, run_id: Optional[int] = None,
) -> Event:
    """Reduce stock of all products in a category across all matching suppliers."""
    from app.simulation.randomizer import stock_drop_rate
    rate = stock_drop_rate()

    product_repo = ProductRepository(session)
    supplier_repo = SupplierRepository(session)

    products = product_repo.get_by_category(category_id)
    suppliers = supplier_repo.get_by_category(category_id)

    for supplier in suppliers:
        for product in products:
            current = supplier.get_stock(product.id)
            if current > 0:
                new_qty = int(current * (1 - rate))
                supplier_repo.update_stock(supplier.id, product.id, new_qty)

    event = Event(
        id=0,
        type=EventType.CATEGORY_STOCK_DROP,
        target_id=category_id,
        effect_value=rate,
        start_tick=tick_number,
        end_tick=tick_number,
        is_active=False,
        created_at=utcnow(),
    )
    return EventRepository(session).save(event, run_id=run_id)


# ---------------------------------------------------------------------------
# Dispatch table — maps EventType to its handler
# ---------------------------------------------------------------------------

EFFECT_HANDLERS: dict[EventType, callable] = {
    EventType.PRODUCT_INFLATION:      apply_product_inflation,
    EventType.CATEGORY_INFLATION:     apply_category_inflation,
    EventType.PRODUCT_STOCK_DROP:     apply_product_stock_drop,
    EventType.CATEGORY_STOCK_DROP:    apply_category_stock_drop,
    EventType.PRODUCT_EMBARGO:        apply_product_embargo,
    EventType.CATEGORY_EMBARGO:       apply_category_embargo,
    EventType.PRODUCT_UNAVAILABILITY: apply_product_unavailability,
}


def _target_name(session: Session, event_type: EventType, target_id: int) -> str:
    """Resolve the human-readable name of the event target (product or category)."""
    from app.persistence.models.product import ProductModel
    from app.persistence.models.product_category import ProductCategoryModel

    definition = get_definition(event_type)
    model = ProductModel if definition.targets == "product" else ProductCategoryModel
    row = session.get(model, target_id)
    return row.name if row else f"#{target_id}"


def _journal_message(event: Event, definition, target_name: str) -> str:
    """Build the French journal message, e.g. '⚠ Embargo produit : Café — jusqu'au tick 24'."""
    base = f"⚠ {definition.label_fr} : {target_name}"

    if event.type in (EventType.PRODUCT_INFLATION, EventType.CATEGORY_INFLATION):
        return f"{base} — prix ×{event.effect_value:.2f} jusqu'au tick {event.end_tick}"

    if event.type in (EventType.PRODUCT_STOCK_DROP, EventType.CATEGORY_STOCK_DROP):
        return f"{base} — stock -{event.effect_value * 100:.0f}%"

    # Embargo / unavailability — blocking events, no numeric effect
    return f"{base} — jusqu'au tick {event.end_tick}"


def apply_event(
    session: Session,
    event_type: EventType,
    target_id: int,
    tick_number: int,
    run_id: Optional[int] = None,
) -> Event:
    """Entry point called by trigger.py — dispatches to the right handler."""
    handler = EFFECT_HANDLERS[event_type]
    event = handler(session, target_id, tick_number, run_id=run_id)

    from app.observability.metrics import metrics
    metrics.record_event_triggered(event_type.value)

    from app.logging.business_log import log_event
    definition = get_definition(event_type)
    log_event(
        session, tick_number, "warning",
        _journal_message(event, definition, _target_name(session, event_type, target_id)),
        run_id=run_id,
        event_type=event_type.value,
        target_id=target_id,
    )

    return event
