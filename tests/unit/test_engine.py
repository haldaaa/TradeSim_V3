"""Unit tests — simulation engine components."""

import pytest

from app.domain.entities.company import Company
from app.domain.entities.product import Product
from app.domain.entities.supplier import Supplier
from app.simulation.state import SimulationState
from app.domain.enums import SimulationStatus


# ── SimulationState ──────────────────────────────────────────────────────────

def test_initial_state():
    state = SimulationState()
    assert state.status == SimulationStatus.IDLE
    assert state.current_tick == 0


def test_start():
    state = SimulationState()
    state.start()
    assert state.status == SimulationStatus.RUNNING
    assert state.started_at is not None


def test_pause_requires_running():
    state = SimulationState()
    state.pause()  # Should do nothing silently
    assert state.status == SimulationStatus.IDLE


def test_pause_resume_cycle():
    state = SimulationState()
    state.start()
    state.pause()
    assert state.status == SimulationStatus.PAUSED
    assert state.paused_at is not None
    state.resume()
    assert state.status == SimulationStatus.RUNNING
    assert state.paused_at is None


def test_stop_resets_tick():
    state = SimulationState()
    state.start()
    state.increment_tick()
    state.increment_tick()
    state.stop()
    assert state.current_tick == 0
    assert state.status == SimulationStatus.STOPPED


def test_increment_tick():
    state = SimulationState()
    state.start()
    assert state.increment_tick() == 1
    assert state.increment_tick() == 2
    assert state.current_tick == 2


# ── Supplier domain entity ───────────────────────────────────────────────────

def test_supplier_restock_capped_at_max():
    s = Supplier(id=1, name="S", category_id=1, stock={1: 480}, stock_max=500)
    s.restock(product_id=1, quantity=100)
    assert s.get_stock(1) == 500  # Capped


def test_supplier_deduct_stock():
    s = Supplier(id=1, name="S", category_id=1, stock={1: 50})
    s.deduct_stock(product_id=1, quantity=10)
    assert s.get_stock(1) == 40


def test_supplier_deduct_raises_if_insufficient():
    s = Supplier(id=1, name="S", category_id=1, stock={1: 5})
    with pytest.raises(ValueError):
        s.deduct_stock(product_id=1, quantity=10)


# ── Company domain entity ────────────────────────────────────────────────────

def test_company_selling_price():
    c = Company(id=1, name="C", budget=1000.0, margin_rate=0.25)
    assert c.selling_price(8.0) == 10.0  # 8 * 1.25


def test_company_can_afford():
    c = Company(id=1, name="C", budget=100.0, margin_rate=0.1)
    assert c.can_afford(unit_price=10.0, quantity=5) is True
    assert c.can_afford(unit_price=10.0, quantity=15) is False


def test_company_inventory_operations():
    c = Company(id=1, name="C", budget=1000.0, margin_rate=0.1)
    c.add_to_inventory(product_id=1, quantity=20)
    assert c.get_inventory(1) == 20
    c.deduct_from_inventory(product_id=1, quantity=5)
    assert c.get_inventory(1) == 15


def test_company_deduct_raises_if_insufficient():
    c = Company(id=1, name="C", budget=1000.0, margin_rate=0.1, inventory={1: 3})
    with pytest.raises(ValueError):
        c.deduct_from_inventory(product_id=1, quantity=10)
