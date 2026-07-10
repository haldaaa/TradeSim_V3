from fastapi import APIRouter

from app.api.schemas.simulation import ConfigResponse, ConfigUpdateRequest
from app.config.settings import settings

router = APIRouter(prefix="/config", tags=["config"])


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
        supplier_restock_rate=settings.supplier_restock_rate,
        customer_consumption_rate_min=settings.customer_consumption_rate_min,
        customer_consumption_rate_max=settings.customer_consumption_rate_max,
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
def update_config(body: ConfigUpdateRequest):
    """
    Update simulation parameters at runtime (in-memory only — not persisted to .env).
    Changes take effect on the next tick.
    """
    for field, value in body.model_dump(exclude_none=True).items():
        if hasattr(settings, field):
            object.__setattr__(settings, field, value)

    return get_config()
