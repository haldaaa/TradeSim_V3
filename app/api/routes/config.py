from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.api.schemas.simulation import ConfigResponse, ConfigUpdateRequest
from app.config.settings import settings
from app.domain.optional_rules import RULE_REGISTRY
from app.logging.business_log import log_event
from app.logging.setup import get_tech_logger
from app.persistence.database import get_session
from app.simulation.state import simulation_state

router = APIRouter(prefix="/config", tags=["config"])

# Min/max pairs that must stay coherent even when only ONE bound is updated.
# The schema validator only catches min > max when both fields are in the same
# request — here we check the requested value against the CURRENT settings.
_BOUND_PAIRS = [
    ("customer_consumption_rate_min", "customer_consumption_rate_max"),
    ("company_purchase_quantity_min", "company_purchase_quantity_max"),
    ("inflation_factor_min", "inflation_factor_max"),
    ("stock_drop_rate_min", "stock_drop_rate_max"),
]


def _validate_against_current(updates: dict) -> None:
    """Reject a partial update that would leave min > max in settings."""
    for min_field, max_field in _BOUND_PAIRS:
        new_min = updates.get(min_field, getattr(settings, min_field))
        new_max = updates.get(max_field, getattr(settings, max_field))
        if new_min > new_max:
            raise HTTPException(
                status_code=422,
                detail=f"{min_field} ({new_min}) must be <= {max_field} ({new_max})",
            )


@router.get("", response_model=ConfigResponse)
def get_config():
    """Returns the current simulation configuration (in-memory)."""
    return ConfigResponse(
        tick_duration_seconds=settings.tick_duration_seconds,
        company_purchase_probability=settings.company_purchase_probability,
        company_purchase_quantity_min=settings.company_purchase_quantity_min,
        company_purchase_quantity_max=settings.company_purchase_quantity_max,
        company_purchase_products_max=settings.company_purchase_products_max,
        company_bankruptcy_threshold=settings.company_bankruptcy_threshold,
        supplier_production_per_tick=settings.supplier_production_per_tick,
        customer_consumption_rate_min=settings.customer_consumption_rate_min,
        customer_consumption_rate_max=settings.customer_consumption_rate_max,
        operating_costs_enabled=settings.operating_costs_enabled,
        company_operating_cost=settings.company_operating_cost,
        operating_cost_period_ticks=settings.operating_cost_period_ticks,
        max_concurrent_events=settings.max_concurrent_events,
        inflation_factor_min=settings.inflation_factor_min,
        inflation_factor_max=settings.inflation_factor_max,
        inflation_duration_ticks=settings.inflation_duration_ticks,
        stock_drop_rate_min=settings.stock_drop_rate_min,
        stock_drop_rate_max=settings.stock_drop_rate_max,
        embargo_duration_ticks=settings.embargo_duration_ticks,
        unavailability_duration_ticks=settings.unavailability_duration_ticks,
        dynamic_entity_creation_enabled=settings.dynamic_entity_creation_enabled,
        # Per-event config
        event_product_inflation_enabled=settings.event_product_inflation_enabled,
        event_product_inflation_probability=settings.event_product_inflation_probability,
        event_category_inflation_enabled=settings.event_category_inflation_enabled,
        event_category_inflation_probability=settings.event_category_inflation_probability,
        event_product_stock_drop_enabled=settings.event_product_stock_drop_enabled,
        event_product_stock_drop_probability=settings.event_product_stock_drop_probability,
        event_category_stock_drop_enabled=settings.event_category_stock_drop_enabled,
        event_category_stock_drop_probability=settings.event_category_stock_drop_probability,
        event_product_embargo_enabled=settings.event_product_embargo_enabled,
        event_product_embargo_probability=settings.event_product_embargo_probability,
        event_category_embargo_enabled=settings.event_category_embargo_enabled,
        event_category_embargo_probability=settings.event_category_embargo_probability,
        event_product_unavailability_enabled=settings.event_product_unavailability_enabled,
        event_product_unavailability_probability=settings.event_product_unavailability_probability,
    )


@router.put("", response_model=ConfigResponse)
def update_config(body: ConfigUpdateRequest, session: Session = Depends(get_session)):
    """
    Update simulation parameters at runtime (in-memory only — not persisted to .env).
    Changes take effect on the next tick.

    Switching an optional rule on or off is written to the journal: the market
    behaviour changes at that instant, and one must be able to tell afterwards
    why the curves changed shape.
    """
    updates = body.model_dump(exclude_none=True)
    _validate_against_current(updates)

    before = {
        rule.id: getattr(settings, rule.enabled_setting, None)
        for rule in RULE_REGISTRY.values()
    }

    for field, value in updates.items():
        if hasattr(settings, field):
            object.__setattr__(settings, field, value)

    _log_rule_toggles(session, before)

    return get_config()


def _log_rule_toggles(session: Session, before: dict) -> None:
    """
    Write a journal entry for every optional rule that just changed state.

    Best effort on purpose: the configuration lives in memory and must stay
    editable even if the database is unavailable. A failed journal write is
    reported but never prevents the setting from being applied.
    """
    for rule in RULE_REGISTRY.values():
        now = getattr(settings, rule.enabled_setting, None)
        if before.get(rule.id) == now:
            continue
        try:
            log_event(
                session,
                simulation_state.current_tick,
                "warning",
                f"⚙️ Règle {'activée' if now else 'désactivée'} : {rule.label}",
                run_id=simulation_state.current_run_id,
                rule=rule.id,
                category=rule.category,
                enabled=bool(now),
            )
        except Exception as exc:  # noqa: BLE001 — never block a config change
            get_tech_logger().warning(
                "tradesim.config.rule_toggle_log_failed", rule=rule.id, error=str(exc),
            )
