"""
Unit tests — the optional-rules plug-in mechanism, and the operating costs rule.

The mechanism matters as much as the rule: the engine must never name a rule,
a disabled rule must not run, and a faulty rule must not take the tick down.
"""

import pytest

from app.config.settings import settings
from app.domain.optional_rules import (
    CATEGORY_ECONOMY,
    CATEGORY_LABELS,
    HOOK_AFTER_SALES,
    HOOK_LABELS,
    RULE_REGISTRY,
    OptionalRule,
    is_rule_enabled,
    register_rule,
    rules_at,
    rules_by_category,
)
from app.observability.metrics import Metrics
# Importing the package is what discovers and registers every rule.
from app.simulation import rules as rules_pkg
from app.simulation.rules.operating_costs import is_levy_tick


@pytest.fixture
def restore_settings():
    """Settings is a live singleton — put back what the test changed."""
    saved = (
        settings.operating_costs_enabled,
        settings.company_operating_cost,
        settings.operating_cost_period_ticks,
    )
    yield
    (
        settings.operating_costs_enabled,
        settings.company_operating_cost,
        settings.operating_cost_period_ticks,
    ) = saved


def _configure(enabled=True, amount=500.0, period=10):
    object.__setattr__(settings, "operating_costs_enabled", enabled)
    object.__setattr__(settings, "company_operating_cost", amount)
    object.__setattr__(settings, "operating_cost_period_ticks", period)


# ── Levy timing ──────────────────────────────────────────────────────────────
# is_levy_tick answers "is it due?" only. Whether the rule is switched on is
# decided by the runner, not by the rule itself.

def test_levy_only_on_multiples_of_the_period(restore_settings):
    _configure(period=10)
    assert is_levy_tick(10) is True
    assert is_levy_tick(20) is True
    for tick in (1, 5, 9, 11, 19):
        assert is_levy_tick(tick) is False


def test_period_of_one_charges_every_tick(restore_settings):
    _configure(period=1)
    assert all(is_levy_tick(t) for t in (1, 2, 3, 47))


def test_zero_amount_never_charges(restore_settings):
    """A zero amount is equivalent to switching the rule off — no special case."""
    _configure(amount=0.0, period=10)
    assert is_levy_tick(10) is False


def test_zero_period_never_charges(restore_settings):
    _configure(period=0)
    assert is_levy_tick(10) is False


# ── The rule is properly plugged in ──────────────────────────────────────────

def test_operating_costs_is_registered_under_economy():
    rule = RULE_REGISTRY["operating_costs"]
    assert rule.category == CATEGORY_ECONOMY
    assert rule.reversible is True
    assert rule.enabled_setting == "operating_costs_enabled"


def test_the_rule_is_plugged_into_a_real_hook():
    rule = RULE_REGISTRY["operating_costs"]
    assert rule.hook == HOOK_AFTER_SALES
    assert rule in rules_at(HOOK_AFTER_SALES)
    assert rule.hook_label == HOOK_LABELS[HOOK_AFTER_SALES]


def test_the_rule_carries_the_function_that_runs_it():
    assert callable(RULE_REGISTRY["operating_costs"].handler)


def test_rules_grouped_by_category():
    grouped = rules_by_category()
    assert "operating_costs" in [r.id for r in grouped[CATEGORY_ECONOMY]]


# ── Guarantees that must hold for EVERY rule, present and future ─────────────

def test_every_rule_points_at_real_settings():
    """Guards against a rule referencing a setting that does not exist."""
    for rule in RULE_REGISTRY.values():
        assert hasattr(settings, rule.enabled_setting), rule.id
        for name in rule.parameter_settings:
            assert hasattr(settings, name), f"{rule.id} -> {name}"


def test_every_rule_is_documented():
    for rule in RULE_REGISTRY.values():
        assert rule.label and rule.description
        assert rule.hook in HOOK_LABELS
        assert rule.category in CATEGORY_LABELS
        # Every parameter explains itself — the UI renders these as-is
        assert all(role for role in rule.parameters.values()), rule.id


def test_registering_twice_is_refused():
    existing = RULE_REGISTRY["operating_costs"]
    with pytest.raises(ValueError, match="already registered"):
        register_rule(existing)


def test_an_unknown_hook_is_refused():
    with pytest.raises(ValueError, match="Unknown hook"):
        register_rule(OptionalRule(
            id="bogus_hook", category=CATEGORY_ECONOMY, label="x", description="x",
            hook="nowhere", enabled_setting="operating_costs_enabled", handler=lambda *a, **k: None,
        ))


def test_an_unknown_category_is_refused():
    with pytest.raises(ValueError, match="Unknown category"):
        register_rule(OptionalRule(
            id="bogus_category", category="wat", label="x", description="x",
            hook=HOOK_AFTER_SALES, enabled_setting="operating_costs_enabled",
            handler=lambda *a, **k: None,
        ))


# ── The runner: enabled/disabled and fault isolation ─────────────────────────

@pytest.fixture
def temp_rule():
    """Register a throwaway rule, then take it back out of the global registry."""
    calls = []

    def handler(session, tick_number, run_id=None):
        calls.append(tick_number)
        return "ran"

    rule = register_rule(OptionalRule(
        id="_test_rule", category=CATEGORY_ECONOMY, label="Test", description="Test",
        hook=HOOK_AFTER_SALES, enabled_setting="operating_costs_enabled", handler=handler,
    ))
    yield rule, calls
    RULE_REGISTRY.pop("_test_rule", None)


def test_an_enabled_rule_runs_and_returns_its_result(temp_rule, restore_settings):
    rule, calls = temp_rule
    _configure(enabled=True)

    results = rules_pkg.run_rules_at(HOOK_AFTER_SALES, session=None, tick_number=7)

    assert calls == [7]
    assert results["_test_rule"] == "ran"


def test_a_disabled_rule_does_not_run(temp_rule, restore_settings):
    rule, calls = temp_rule
    _configure(enabled=False)

    results = rules_pkg.run_rules_at(HOOK_AFTER_SALES, session=None, tick_number=7)

    assert calls == []
    assert "_test_rule" not in results


def test_a_failing_rule_does_not_break_the_tick(restore_settings):
    """An optional rule blowing up must never take the whole tick down."""
    def explode(session, tick_number, run_id=None):
        raise RuntimeError("boom")

    register_rule(OptionalRule(
        id="_exploding_rule", category=CATEGORY_ECONOMY, label="Boom", description="Boom",
        hook=HOOK_AFTER_SALES, enabled_setting="operating_costs_enabled", handler=explode,
    ))
    _configure(enabled=True)
    try:
        results = rules_pkg.run_rules_at(HOOK_AFTER_SALES, session=None, tick_number=7)
        assert "_exploding_rule" not in results   # skipped, not crashed
    finally:
        RULE_REGISTRY.pop("_exploding_rule", None)


def test_is_rule_enabled_reads_live_settings(restore_settings):
    _configure(enabled=True)
    assert is_rule_enabled("operating_costs") is True
    object.__setattr__(settings, "operating_costs_enabled", False)
    assert is_rule_enabled("operating_costs") is False


# ── Metrics owned by a rule ──────────────────────────────────────────────────

def test_a_rule_counter_accumulates():
    m = Metrics()
    m.increment_rule_counter("operating_costs_eur_total", 15000.0, "help")
    m.increment_rule_counter("operating_costs_eur_total", 14000.0, "help")
    assert m.rule_counters["operating_costs_eur_total"] == 29000.0


def test_a_rule_gauge_reflects_the_present():
    m = Metrics()
    m.set_rule_gauge("companies_insolvent_at_levy", 2, "help")
    m.set_rule_gauge("companies_insolvent_at_levy", 0, "help")
    assert m.rule_gauges["companies_insolvent_at_levy"] == 0


def test_rule_metrics_are_exposed_with_their_help_text():
    m = Metrics()
    m.increment_rule_counter("operating_costs_eur_total", 500.0, "Cumulated operating costs")
    m.set_rule_gauge("companies_insolvent_at_levy", 1, "Companies pushed below threshold")
    out = m.to_prometheus()

    assert "tradesim_operating_costs_eur_total 500.0" in out
    assert "# HELP tradesim_operating_costs_eur_total Cumulated operating costs" in out
    assert "# TYPE tradesim_operating_costs_eur_total counter" in out
    assert "tradesim_companies_insolvent_at_levy 1" in out
    assert "# TYPE tradesim_companies_insolvent_at_levy gauge" in out


def test_reset_clears_rule_metrics_but_keeps_rules_state():
    """Values describe a run; the rules state describes the configuration."""
    m = Metrics()
    m.increment_rule_counter("operating_costs_eur_total", 500.0, "help")
    m.set_rules_state({"operating_costs": ("economy", 1)})

    m.reset()

    assert m.rule_counters == {}
    assert m.rule_gauges == {}
    assert m.rules_state == {"operating_costs": ("economy", 1)}


def test_rules_state_is_exposed_with_both_labels():
    m = Metrics()
    m.set_rules_state({"operating_costs": ("economy", 1)})
    out = m.to_prometheus()
    assert 'tradesim_rule_enabled{rule="operating_costs",category="economy"} 1' in out
