from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class SimulationStatusResponse(BaseModel):
    status: str
    current_tick: int
    current_run_id: int | None
    started_at: datetime | None
    paused_at: datetime | None
    active_companies: int
    active_suppliers: int
    total_transactions: int
    total_events: int


class TickResponse(BaseModel):
    tick_number: int
    started_at: datetime
    ended_at: datetime
    active_companies: int
    active_suppliers: int
    b2b_transactions: int
    b2c_transactions: int
    events_triggered: int
    duration_ms: float


class TransactionResponse(BaseModel):
    id: int
    type: str
    product_id: int
    quantity: int
    unit_price: float
    total_price: float
    seller_id: int
    buyer_id: int
    tick_number: int
    created_at: datetime


class EventResponse(BaseModel):
    id: int
    type: str
    target_id: int
    effect_value: float
    start_tick: int
    end_tick: int
    is_active: bool
    created_at: datetime


class CompanyResponse(BaseModel):
    """Current state of a company — including its tax rate."""
    id: int
    name: str
    budget: float
    margin_rate: float
    tax_rate: float
    inventory_units: int
    is_active: bool
    is_seed: bool


class CompanyChargeResponse(BaseModel):
    """One charge paid by one company — amount = base_amount x tax_rate."""
    id: int
    company_id: int
    company_name: str
    charge_type: str
    amount: float
    base_amount: float
    tax_rate: float
    tick_number: int
    created_at: datetime


class CompanyChargeSummaryResponse(BaseModel):
    """What a company paid in total — includes companies that are already gone."""
    company_id: int
    company_name: str
    total_paid: float
    charges_count: int
    first_tick: int
    last_tick: int


class SimulationLogResponse(BaseModel):
    id: int
    tick_number: int
    level: str
    message: str
    created_at: datetime


class ConfigResponse(BaseModel):
    tick_duration_seconds: int
    company_purchase_probability: float
    company_purchase_quantity_min: int
    company_purchase_quantity_max: int
    company_purchase_products_max: int
    company_bankruptcy_threshold: float
    supplier_restock_rate: float
    customer_consumption_rate_min: float
    customer_consumption_rate_max: float
    # Optional rule — operating costs
    operating_costs_enabled: bool
    company_operating_cost: float
    operating_cost_period_ticks: int
    max_concurrent_events: int
    inflation_factor_min: float
    inflation_factor_max: float
    inflation_duration_ticks: int
    stock_drop_rate_min: float
    stock_drop_rate_max: float
    embargo_duration_ticks: int
    unavailability_duration_ticks: int
    dynamic_entity_creation_enabled: bool
    # Per-event toggles and probabilities
    event_product_inflation_enabled: bool
    event_product_inflation_probability: float
    event_category_inflation_enabled: bool
    event_category_inflation_probability: float
    event_product_stock_drop_enabled: bool
    event_product_stock_drop_probability: float
    event_category_stock_drop_enabled: bool
    event_category_stock_drop_probability: float
    event_product_embargo_enabled: bool
    event_product_embargo_probability: float
    event_category_embargo_enabled: bool
    event_category_embargo_probability: float
    event_product_unavailability_enabled: bool
    event_product_unavailability_probability: float


class ConfigUpdateRequest(BaseModel):
    """
    Partial update of simulation parameters.
    All values are validated at the boundary — invalid ranges raise HTTP 422.
    """
    tick_duration_seconds: int | None = Field(
        default=None, ge=1, le=3600,
        description="Tick duration in seconds (1–3600)"
    )
    company_purchase_probability: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Probability a company buys per tick (0–1)"
    )
    company_purchase_quantity_min: int | None = Field(
        default=None, ge=1,
        description="Minimum units purchased per product per order"
    )
    company_purchase_quantity_max: int | None = Field(
        default=None, ge=1,
        description="Maximum units purchased per product per order"
    )
    company_purchase_products_max: int | None = Field(
        default=None, ge=1, le=20,
        description="Max distinct products a company can buy per tick"
    )
    company_bankruptcy_threshold: float | None = Field(
        default=None, ge=0.0,
        description="Budget below which a company goes bankrupt"
    )
    supplier_restock_rate: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Fraction of stock_max added to each supplier per tick (0–1)"
    )
    customer_consumption_rate_min: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Minimum customer consumption rate per tick (0–1)"
    )
    customer_consumption_rate_max: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Maximum customer consumption rate per tick (0–1)"
    )
    # --- Optional rule: operating costs ---
    operating_costs_enabled: bool | None = None
    company_operating_cost: float | None = Field(
        default=None, ge=0.0,
        description="Amount charged to each active company on every levy (EUR)"
    )
    operating_cost_period_ticks: int | None = Field(
        default=None, ge=1, le=1000,
        description="Ticks between two levies (1 = every tick)"
    )

    max_concurrent_events: int | None = Field(
        default=None, ge=0, le=10,
        description="Maximum number of simultaneously active events"
    )
    inflation_factor_min: float | None = Field(
        default=None, ge=1.0, le=10.0,
        description="Minimum price multiplier for inflation events (e.g., 1.1 = +10%)"
    )
    inflation_factor_max: float | None = Field(
        default=None, ge=1.0, le=10.0,
        description="Maximum price multiplier for inflation events (e.g., 1.5 = +50%)"
    )
    inflation_duration_ticks: int | None = Field(
        default=None, ge=1,
        description="Default duration of an inflation event (in ticks)"
    )
    stock_drop_rate_min: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Minimum stock drop rate (0.2 = -20%)"
    )
    stock_drop_rate_max: float | None = Field(
        default=None, ge=0.0, le=1.0,
        description="Maximum stock drop rate (0.6 = -60%)"
    )
    embargo_duration_ticks: int | None = Field(
        default=None, ge=1,
        description="Default duration of an embargo event (in ticks)"
    )
    unavailability_duration_ticks: int | None = Field(
        default=None, ge=1,
        description="Default duration of an unavailability event (in ticks)"
    )
    dynamic_entity_creation_enabled: bool | None = None

    # Per-event toggles (enabled/disabled)
    event_product_inflation_enabled: bool | None = None
    event_category_inflation_enabled: bool | None = None
    event_product_stock_drop_enabled: bool | None = None
    event_category_stock_drop_enabled: bool | None = None
    event_product_embargo_enabled: bool | None = None
    event_category_embargo_enabled: bool | None = None
    event_product_unavailability_enabled: bool | None = None

    # Per-event probabilities (0.0–1.0)
    event_product_inflation_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_category_inflation_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_product_stock_drop_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_category_stock_drop_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_product_embargo_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_category_embargo_probability: float | None = Field(default=None, ge=0.0, le=1.0)
    event_product_unavailability_probability: float | None = Field(default=None, ge=0.0, le=1.0)

    @model_validator(mode="after")
    def validate_ranges(self) -> "ConfigUpdateRequest":
        """Cross-field validations that cannot be expressed with single-field constraints."""
        if (
            self.customer_consumption_rate_min is not None
            and self.customer_consumption_rate_max is not None
            and self.customer_consumption_rate_min > self.customer_consumption_rate_max
        ):
            raise ValueError(
                "customer_consumption_rate_min must be <= customer_consumption_rate_max"
            )

        if (
            self.company_purchase_quantity_min is not None
            and self.company_purchase_quantity_max is not None
            and self.company_purchase_quantity_min > self.company_purchase_quantity_max
        ):
            raise ValueError(
                "company_purchase_quantity_min must be <= company_purchase_quantity_max"
            )

        if (
            self.inflation_factor_min is not None
            and self.inflation_factor_max is not None
            and self.inflation_factor_min > self.inflation_factor_max
        ):
            raise ValueError("inflation_factor_min must be <= inflation_factor_max")

        if (
            self.stock_drop_rate_min is not None
            and self.stock_drop_rate_max is not None
            and self.stock_drop_rate_min > self.stock_drop_rate_max
        ):
            raise ValueError("stock_drop_rate_min must be <= stock_drop_rate_max")

        return self
