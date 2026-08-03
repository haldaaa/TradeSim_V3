"""Unit tests — per-company tax rate (computation and bounds)."""

import pytest

from app.domain.entities.company import Company
from app.domain.rules import (
    DEFAULT_TAX_RATE,
    TAX_RATE_MAX,
    TAX_RATE_MIN,
    clamp_tax_rate,
)
from app.observability.metrics import Metrics


def _company(tax_rate: float = 1.0) -> Company:
    return Company(id=1, name="Gala Store", budget=3000.0, margin_rate=0.2, tax_rate=tax_rate)


# ── What a company owes ──────────────────────────────────────────────────────

def test_default_rate_means_everyone_pays_the_base_amount():
    assert _company().tax_rate == 1.0
    assert _company().operating_cost(150.0) == 150.0


def test_a_raised_rate_increases_what_is_owed():
    assert _company(tax_rate=1.8).operating_cost(150.0) == 270.0


def test_a_lowered_rate_reduces_what_is_owed():
    assert _company(tax_rate=0.5).operating_cost(150.0) == 75.0


def test_a_zero_rate_exempts_the_company():
    assert _company(tax_rate=0.0).operating_cost(150.0) == 0.0


def test_the_global_amount_still_steers_everyone():
    """Raising the market-wide amount scales every company, gaps preserved."""
    standard, taxed = _company(1.0), _company(2.0)

    assert (standard.operating_cost(150.0), taxed.operating_cost(150.0)) == (150.0, 300.0)
    assert (standard.operating_cost(200.0), taxed.operating_cost(200.0)) == (200.0, 400.0)
    # The ratio between them never moves
    assert taxed.operating_cost(200.0) / standard.operating_cost(200.0) == 2.0


def test_amount_is_rounded_to_cents():
    assert _company(tax_rate=1.337).operating_cost(150.0) == 200.55


# ── Bounds ───────────────────────────────────────────────────────────────────

def test_bounds_are_zero_to_five():
    assert (TAX_RATE_MIN, TAX_RATE_MAX) == (0.0, 5.0)
    assert DEFAULT_TAX_RATE == 1.0


def test_an_excessive_rate_is_brought_back_into_range():
    """A mis-tuned event is corrected, never rejected."""
    assert clamp_tax_rate(99.0) == TAX_RATE_MAX
    assert clamp_tax_rate(-3.0) == TAX_RATE_MIN


def test_a_rate_inside_the_range_is_kept():
    assert clamp_tax_rate(1.8) == 1.8
    assert clamp_tax_rate(0.5) == 0.5


# ── Metrics ──────────────────────────────────────────────────────────────────

def _snapshot(m: Metrics, **overrides):
    payload = dict(
        budget_total=1000.0, budget_avg=500.0,
        tax_rate_avg=1.0, tax_rate_max=1.0, companies_taxed_above_standard=0,
        inventory_units=0, out_of_stock=0, under_inflation=0, blocked_products=0,
        price_index=100.0, tick_duration_ms=0.0,
        stock_by_category={}, price_by_product={}, active_events_by_type={},
    )
    payload.update(overrides)
    m.set_business_snapshot(**payload)


def test_tax_spread_is_exposed():
    m = Metrics()
    _snapshot(m, tax_rate_avg=1.25, tax_rate_max=2.0, companies_taxed_above_standard=3)
    out = m.to_prometheus()

    assert "tradesim_tax_rate_avg 1.25" in out
    assert "tradesim_tax_rate_max 2.0" in out
    assert "tradesim_companies_taxed_above_standard 3" in out


def test_tax_metrics_return_to_neutral_on_reset():
    m = Metrics()
    _snapshot(m, tax_rate_avg=1.25, tax_rate_max=2.0, companies_taxed_above_standard=3)

    m.reset()

    assert m.tax_rate_avg == 1.0      # neutral, not zero
    assert m.tax_rate_max == 1.0
    assert m.companies_taxed_above_standard == 0
