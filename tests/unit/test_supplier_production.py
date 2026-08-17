"""
Unit tests — limited supplier production.

The point of this rule is not that suppliers produce less. It is that a shortage
can now LAST: with the old percentage-of-maximum refill, whatever was bought was
put back the next tick, so demand could never outrun supply. Measured before the
change: zero stockout in 3 834 ticks, against a demand of ~2.9 units per product
per tick and a supply of 150.

These tests pin the two behaviours that make that difference real.
"""

from app.domain.entities.event import Event
from app.domain.entities.supplier import Supplier
from app.domain.enums import EventType
from app.domain.rules import get_effective_production
from app.utils import utcnow


def _supplier(production: int = 5, stock_max: int = 500, stock=None) -> Supplier:
    return Supplier(
        id=1, name="Quartz Logistics", category_id=1,
        stock=stock or {}, stock_max=stock_max, production_per_tick=production,
    )


def _event(event_type: EventType, target_id: int, factor: float) -> Event:
    return Event(
        id=1, type=event_type, target_id=target_id, effect_value=factor,
        start_tick=1, end_tick=10, is_active=True, created_at=utcnow(),
    )


# ── La production est une quantité, pas un pourcentage ───────────────────────

def test_production_does_not_depend_on_the_maximum_stock():
    """The old behaviour tied output to stock_max, so a big supplier refilled
    faster the more it could hold — the opposite of scarcity."""
    small = _supplier(production=5, stock_max=100)
    large = _supplier(production=5, stock_max=5000)

    assert get_effective_production(small, []) == 5
    assert get_effective_production(large, []) == 5


def test_a_supplier_keeps_its_own_capacity():
    """Capacity is stored per supplier so one factory can differ from another."""
    assert get_effective_production(_supplier(production=2), []) == 2
    assert get_effective_production(_supplier(production=40), []) == 40


def test_production_can_be_switched_off():
    assert get_effective_production(_supplier(production=0), []) == 0


# ── Le chemin par lequel un événement viendra se brancher ────────────────────

def test_no_event_targets_a_supplier_today_so_capacity_is_untouched():
    """Every V1 event aims at a product or a category. None of them may be
    mistaken for a supplier event just because the target id happens to match."""
    supplier = _supplier(production=5)
    events = [
        _event(EventType.PRODUCT_INFLATION, target_id=1, factor=0.1),
        _event(EventType.CATEGORY_EMBARGO, target_id=1, factor=0.1),
        _event(EventType.PRODUCT_STOCK_DROP, target_id=1, factor=0.1),
    ]

    assert get_effective_production(supplier, events) == 5


def test_capacity_is_never_negative():
    """A future event with a brutal factor must empty the output, not invert it."""
    supplier = _supplier(production=5)
    supplier.production_per_tick = -3          # valeur aberrante en base
    assert get_effective_production(supplier, []) == 0


# ── Ce que la production change pour le stock ────────────────────────────────

def test_a_supplier_fills_up_slowly_instead_of_instantly():
    """From empty, reaching the maximum now takes many ticks. That delay IS the
    scarcity: it is the window during which companies compete for what is left."""
    supplier = _supplier(production=5, stock_max=500)
    output = get_effective_production(supplier, [])

    ticks_to_fill = -(-supplier.stock_max // output)
    assert ticks_to_fill == 100

    # L'ancien comportement : 30 % de 500 = 150 par tick, soit 4 ticks
    assert -(-supplier.stock_max // int(0.3 * supplier.stock_max)) == 4


def test_production_never_exceeds_the_maximum_stock():
    """Capacity is what is produced, stock_max is what can be held."""
    supplier = _supplier(production=200, stock_max=500, stock={1: 450})

    output = get_effective_production(supplier, [])
    new_quantity = min(supplier.get_stock(1) + output, supplier.stock_max)

    assert output == 200
    assert new_quantity == 500
