"""Unit tests — domain rules and invariants."""

import pytest

from app.domain.entities.company import Company
from app.domain.entities.event import Event
from app.domain.entities.product import Product
from app.domain.entities.supplier import Supplier
from app.domain.enums import EventType
from app.domain.rules import (
    can_company_buy,
    can_customer_buy_from,
    get_effective_price,
    is_category_blocked,
    is_product_blocked,
)
from datetime import datetime

from app.utils import utcnow


def make_event(event_type: EventType, target_id: int, effect_value: float = 1.3) -> Event:
    return Event(
        id=1, type=event_type, target_id=target_id,
        effect_value=effect_value, start_tick=1, end_tick=10,
        is_active=True, created_at=utcnow(),
    )


# ── can_company_buy ──────────────────────────────────────────────────────────

def test_valid_purchase():
    supplier = Supplier(id=1, name="S", category_id=1, stock={1: 100})
    company = Company(id=1, name="C", budget=500.0, margin_rate=0.2)
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    ok, reason = can_company_buy(company, supplier, product, quantity=10, unit_price=8.0)
    assert ok is True
    assert reason == ""


def test_insufficient_budget():
    supplier = Supplier(id=1, name="S", category_id=1, stock={1: 100})
    company = Company(id=1, name="C", budget=50.0, margin_rate=0.2)
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    ok, reason = can_company_buy(company, supplier, product, quantity=10, unit_price=8.0)
    assert ok is False
    assert "budget" in reason.lower() or "afford" in reason.lower()


def test_insufficient_stock():
    supplier = Supplier(id=1, name="S", category_id=1, stock={1: 5})
    company = Company(id=1, name="C", budget=99999.0, margin_rate=0.2)
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    ok, reason = can_company_buy(company, supplier, product, quantity=10, unit_price=8.0)
    assert ok is False
    assert "stock" in reason.lower() or "insufficient" in reason.lower()


def test_inactive_company_cannot_buy():
    supplier = Supplier(id=1, name="S", category_id=1, stock={1: 100})
    company = Company(id=1, name="C", budget=500.0, margin_rate=0.2, is_active=False)
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    ok, _ = can_company_buy(company, supplier, product, quantity=1, unit_price=8.0)
    assert ok is False


def test_inventory_full_blocks_purchase():
    supplier = Supplier(id=1, name="S", category_id=1, stock={1: 100})
    company = Company(id=1, name="C", budget=99999.0, margin_rate=0.2,
                      inventory={1: 295}, inventory_max=300)
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    ok, reason = can_company_buy(company, supplier, product, quantity=10, unit_price=8.0)
    assert ok is False
    assert "inventory" in reason.lower() or "full" in reason.lower()


# ── can_customer_buy_from ────────────────────────────────────────────────────

def test_customer_can_buy():
    company = Company(id=1, name="C", budget=500.0, margin_rate=0.2, inventory={1: 50})
    ok, _ = can_customer_buy_from(company, product_id=1, quantity=10)
    assert ok is True


def test_customer_cannot_buy_insufficient_inventory():
    company = Company(id=1, name="C", budget=500.0, margin_rate=0.2, inventory={1: 3})
    ok, _ = can_customer_buy_from(company, product_id=1, quantity=10)
    assert ok is False


# ── get_effective_price ──────────────────────────────────────────────────────

def test_price_no_events():
    product = Product(id=1, name="Café", base_price=8.0, category_id=1)
    assert get_effective_price(product, []) == 8.0


def test_product_inflation_applied():
    product = Product(id=1, name="Café", base_price=8.0, category_id=1)
    event = make_event(EventType.PRODUCT_INFLATION, target_id=1, effect_value=1.5)
    assert get_effective_price(product, [event]) == round(8.0 * 1.5, 2)


def test_category_inflation_applied():
    product = Product(id=1, name="Café", base_price=8.0, category_id=1)
    event = make_event(EventType.CATEGORY_INFLATION, target_id=1, effect_value=1.2)
    assert get_effective_price(product, [event]) == round(8.0 * 1.2, 2)


def test_highest_inflation_wins():
    product = Product(id=1, name="Café", base_price=8.0, category_id=1)
    e1 = make_event(EventType.PRODUCT_INFLATION, target_id=1, effect_value=1.2)
    e2 = make_event(EventType.CATEGORY_INFLATION, target_id=1, effect_value=1.4)
    assert get_effective_price(product, [e1, e2]) == round(8.0 * 1.4, 2)


# ── is_product_blocked / is_category_blocked ─────────────────────────────────

def test_product_embargo_blocks():
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    event = make_event(EventType.PRODUCT_EMBARGO, target_id=1)
    assert is_product_blocked(product, [event]) is True


def test_product_unavailability_blocks():
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    event = make_event(EventType.PRODUCT_UNAVAILABILITY, target_id=1)
    assert is_product_blocked(product, [event]) is True


def test_inflation_does_not_block():
    product = Product(id=1, name="P", base_price=8.0, category_id=1)
    event = make_event(EventType.PRODUCT_INFLATION, target_id=1)
    assert is_product_blocked(product, [event]) is False


def test_category_embargo_blocks():
    assert is_category_blocked(category_id=1, active_events=[
        make_event(EventType.CATEGORY_EMBARGO, target_id=1)
    ]) is True


def test_category_embargo_does_not_affect_other_category():
    assert is_category_blocked(category_id=2, active_events=[
        make_event(EventType.CATEGORY_EMBARGO, target_id=1)
    ]) is False
