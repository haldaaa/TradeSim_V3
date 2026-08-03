"""Unit tests — business metrics and Prometheus exposition format."""

import pytest

from app.observability.metrics import Metrics


@pytest.fixture
def m() -> Metrics:
    """A fresh metrics instance (never the global singleton)."""
    return Metrics()


# ── Money and volume counters ────────────────────────────────────────────────

def test_b2c_sale_accumulates_revenue_and_units(m):
    m.record_b2c_sale(45.0, 9)
    m.record_b2c_sale(12.5, 2)
    assert m.b2c_revenue_eur_total == 57.5
    assert m.b2c_units_total == 11


def test_b2b_purchase_accumulates_spending_and_units(m):
    m.record_b2b_purchase(160.0, 20)
    assert m.b2b_spending_eur_total == 160.0
    assert m.b2b_units_total == 20


def test_spawn_counters(m):
    m.record_company_spawned()
    m.record_company_spawned()
    m.record_supplier_spawned()
    assert m.companies_spawned_total == 2
    assert m.suppliers_spawned_total == 1


# ── Labeled counters ─────────────────────────────────────────────────────────

def test_blocked_purchases_counted_per_reason(m):
    m.record_purchase_blocked("budget")
    m.record_purchase_blocked("budget")
    m.record_purchase_blocked("stock")
    assert m.purchases_blocked_by_reason == {"budget": 2, "stock": 1}


def test_events_counted_per_type(m):
    m.record_event_triggered("product_embargo")
    m.record_event_triggered("product_inflation")
    m.record_event_triggered("product_embargo")
    assert m.events_triggered_by_type["product_embargo"] == 2
    assert m.events_triggered_by_type["product_inflation"] == 1


# ── Business snapshot ────────────────────────────────────────────────────────

def _snapshot(m, **overrides):
    payload = dict(
        budget_total=12345.678,
        budget_avg=1543.2,
        tax_rate_avg=1.0,
        tax_rate_max=1.0,
        companies_taxed_above_standard=0,
        inventory_units=420,
        out_of_stock=2,
        under_inflation=3,
        blocked_products=1,
        price_index=112.456,
        tick_duration_ms=87.3,
        stock_by_category={"Alimentation": 1200},
        price_by_product={"Café": 11.7},
        active_events_by_type={"product_inflation": 1},
    )
    payload.update(overrides)
    m.set_business_snapshot(**payload)


def test_snapshot_sets_and_rounds_gauges(m):
    _snapshot(m)
    assert m.company_budget_eur == 12345.68     # rounded to cents
    assert m.price_index == 112.46
    assert m.company_inventory_units == 420
    assert m.products_out_of_stock == 2
    assert m.tick_duration_ms == 87.3


def test_snapshot_replaces_previous_values(m):
    """A gauge reflects the present, it does not accumulate."""
    _snapshot(m, budget_total=1000.0, price_by_product={"Café": 8.0})
    _snapshot(m, budget_total=500.0, price_by_product={"Café": 11.7})
    assert m.company_budget_eur == 500.0
    assert m.product_price_by_name == {"Café": 11.7}


# ── Prometheus exposition ────────────────────────────────────────────────────

def test_exposition_includes_business_metrics(m):
    m.record_b2c_sale(45.0, 9)
    _snapshot(m)
    out = m.to_prometheus()

    assert "tradesim_b2c_revenue_eur_total 45.0" in out
    assert "tradesim_company_budget_eur 12345.68" in out
    assert "# TYPE tradesim_b2c_revenue_eur_total counter" in out
    assert "# TYPE tradesim_company_budget_eur gauge" in out


def test_exposition_formats_labels(m):
    m.record_purchase_blocked("budget")
    _snapshot(m)
    out = m.to_prometheus()

    assert 'tradesim_purchases_blocked_total{reason="budget"} 1' in out
    assert 'tradesim_product_price_eur{product="Café"} 11.7' in out
    assert 'tradesim_supplier_stock_units{category="Alimentation"} 1200' in out


def test_exposition_escapes_quotes_in_label_values(m):
    _snapshot(m, price_by_product={'Ca"fe': 1.0})
    assert r'tradesim_product_price_eur{product="Ca\"fe"} 1.0' in m.to_prometheus()


def test_reset_clears_counters_and_gauges(m):
    m.record_b2c_sale(45.0, 9)
    m.record_purchase_blocked("budget")
    _snapshot(m)

    m.reset()

    assert m.b2c_revenue_eur_total == 0.0
    assert m.purchases_blocked_by_reason == {}
    assert m.company_budget_eur == 0.0
    assert m.product_price_by_name == {}
    assert m.price_index == 100.0   # neutral index, not zero
