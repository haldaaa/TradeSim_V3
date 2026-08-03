"""
Optional rule — operating costs (category "economy").

Every N ticks, each active company pays a fixed amount weighted by its own tax
rate. Without this rule money can never leave the market: a company buys at P
and resells at P x (1 + margin), so it wins on every cycle and never loses
anything. Measured before the rule existed: 31 M EUR piled up and only 11
bankruptcies over 3834 ticks.

Everything the rule needs lives in this file — its description, its settings,
what it does, and its own metrics. Deleting this file removes the rule; nothing
else in the codebase mentions it.

Technical footprint
-------------------
Hook      : HOOK_AFTER_SALES (after B2C sales, before the bankruptcy check)
Settings  : operating_costs_enabled (read by the runner, not here),
            company_operating_cost, operating_cost_period_ticks,
            company_bankruptcy_threshold (to count insolvent companies)
Reads     : active companies, and each one's tax_rate
Writes    : companies.budget, company_charges (one row per company),
            simulation_logs (one line per levy)
Metrics   : operating_costs_eur_total, operating_cost_levies_total,
            companies_insolvent_at_levy
Side effects: bankruptcies are triggered indirectly — the check runs right after
            in the same tick and deactivates whoever went below the threshold.
Touches nothing else: no transaction, no stock, no price, no event.
"""

from typing import Optional

from sqlmodel import Session

from app.config.settings import settings
from app.domain.optional_rules import (
    CATEGORY_ECONOMY,
    HOOK_AFTER_SALES,
    OptionalRule,
    register_rule,
)
from app.observability.metrics import metrics
from app.persistence.repositories.company_charge_repo import CompanyChargeRepository
from app.persistence.repositories.company_repo import CompanyRepository

RULE_ID = "operating_costs"


# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------

def is_levy_tick(tick_number: int) -> bool:
    """
    True when operating costs are due on this tick.

    Levies are synchronised: every company pays on the same tick (10, 20, 30...).
    A period of 1 charges every tick; a period <= 0, or an amount of 0, disables
    the levy entirely — no special case needed elsewhere.
    """
    period = settings.operating_cost_period_ticks
    if period <= 0 or settings.company_operating_cost <= 0:
        return False
    return tick_number % period == 0


# ---------------------------------------------------------------------------
# The rule itself
# ---------------------------------------------------------------------------

def charge_operating_costs(
    session: Session,
    tick_number: int,
    run_id: Optional[int] = None,
) -> float:
    """
    Charge every active company its operating cost.

    Plugged in after the customer sales and before the bankruptcy check: a
    company earns, then pays, then we find out whether it survived. A company
    that spent everything on purchases cannot pay — its budget goes negative and
    the bankruptcy check (same tick) deactivates it immediately.

    Returns the total amount charged (0.0 when no levy is due).
    """
    if not is_levy_tick(tick_number):
        return 0.0

    from app.logging.business_log import log_event

    base_amount = settings.company_operating_cost
    company_repo = CompanyRepository(session)
    companies = company_repo.get_all(active_only=True)

    if not companies:
        # No active company left: nothing to levy, and not counted as one either.
        return 0.0

    total_charged = 0.0
    insolvent = 0
    ledger: list[dict] = []

    for company in companies:
        # Each company pays the market-wide amount weighted by its own tax rate.
        due = company.operating_cost(base_amount)
        company.budget = round(company.budget - due, 2)
        company_repo.update_budget_and_status(company)
        total_charged += due
        ledger.append({
            "company_id": company.id,
            "company_name": company.name,
            "amount": due,
            "base_amount": base_amount,
            "tax_rate": company.tax_rate,
        })
        # Not deactivated here — the bankruptcy check owns that decision.
        if company.budget < settings.company_bankruptcy_threshold:
            insolvent += 1

    # Per-company ledger, written in one batch — answers "how much did THIS
    # company pay over time", which an aggregate metric cannot.
    CompanyChargeRepository(session).add_many(
        ledger, tick_number=tick_number, charge_type=RULE_ID, run_id=run_id,
    )

    _record_metrics(total_charged, insolvent)

    # Mention the spread only when rates actually differ, so the usual case
    # stays readable and an unusual one is impossible to miss.
    rates = [company.tax_rate for company in companies]
    spread = (
        f" — taux ×{min(rates):.2f} à ×{max(rates):.2f}"
        if max(rates) != min(rates) else ""
    )

    log_event(
        session, tick_number, "info",
        f"💸 Échéance des charges : {len(companies)} entreprise(s), base {base_amount:.0f}€"
        f" → {total_charged:.0f}€ prélevés{spread}"
        + (f" — {insolvent} en difficulté" if insolvent else ""),
        run_id=run_id,
        companies_charged=len(companies),
        base_amount=base_amount,
        total_charged=round(total_charged, 2),
        tax_rate_min=min(rates),
        tax_rate_max=max(rates),
        insolvent=insolvent,
    )

    return total_charged


def _record_metrics(total_charged: float, insolvent: int) -> None:
    """
    The rule owns its metrics: they are declared here and disappear with the
    file. Names are kept stable so existing Grafana panels keep working.
    """
    metrics.increment_rule_counter(
        "operating_costs_eur_total", total_charged,
        "Cumulated operating costs charged to companies (EUR)",
    )
    metrics.increment_rule_counter(
        "operating_cost_levies_total", 1,
        "Number of operating cost levies applied",
    )
    metrics.set_rule_gauge(
        "companies_insolvent_at_levy", insolvent,
        "Companies pushed below the bankruptcy threshold by the last levy",
    )


# ---------------------------------------------------------------------------
# Registration — this is what plugs the rule into the tick cycle
# ---------------------------------------------------------------------------

RULE = register_rule(OptionalRule(
    id=RULE_ID,
    category=CATEGORY_ECONOMY,
    label="Charges d'exploitation",
    description=(
        "Chaque entreprise active paie un montant fixe à échéance régulière "
        "(loyer, salaires), pondéré par son propre taux d'imposition. Sans cette "
        "règle, l'argent ne peut jamais sortir du marché et les trésoreries "
        "croissent indéfiniment."
    ),
    hook=HOOK_AFTER_SALES,
    enabled_setting="operating_costs_enabled",
    handler=charge_operating_costs,
    parameters={
        "company_operating_cost": "Montant de base prélevé à chaque échéance (€)",
        "operating_cost_period_ticks": "Nombre de ticks entre deux échéances",
    },
    reversible=True,
))
