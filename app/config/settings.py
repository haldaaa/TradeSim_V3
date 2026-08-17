from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Database ---
    database_url: str = "postgresql://postgres:password@localhost:5432/tradesim"

    # --- Observability ---
    # Base URL of Grafana as seen FROM THE BROWSER (the /observability page embeds
    # it in an iframe, and the browser cannot resolve Docker service names).
    grafana_url: str = "http://localhost:3000"
    grafana_dashboard_uid: str = "tradesim"

    # --- Simulation engine ---
    tick_duration_seconds: int = 3

    # --- Suppliers ---
    initial_supplier_count: int = 5
    supplier_initial_stock_min: int = 50
    supplier_initial_stock_max: int = 200
    # Units each supplier produces, per product, per tick. Absolute on purpose:
    # the previous setting was a share of the maximum stock, which refilled a
    # supplier whatever had been taken from it — scarcity could never happen.
    # Measured demand is ~2.9 units per product per tick across the whole market.
    supplier_production_per_tick: int = 5
    supplier_stock_max: int = 500

    # --- Companies ---
    initial_company_count: int = 8
    company_initial_budget_min: float = 1000.0
    company_initial_budget_max: float = 5000.0
    company_purchase_probability: float = 0.6
    company_purchase_quantity_min: int = 1
    company_purchase_quantity_max: int = 20
    company_purchase_products_max: int = 3
    company_bankruptcy_threshold: float = 100.0
    company_inventory_max: int = 300
    company_margin_min: float = 0.05
    company_margin_max: float = 0.40

    # --- Customer market ---
    customer_consumption_rate_min: float = 0.05
    customer_consumption_rate_max: float = 0.20

    # --- Optional rule: operating costs (category "economy") ---
    # Every `operating_cost_period_ticks` ticks, each active company pays
    # `company_operating_cost`. This is the only way money leaves the market.
    # Default calibrated by experiment on a fresh market (8 companies, 1000-5000 EUR):
    #   500 EUR/10 ticks -> collapse: 8 companies down to 3 by tick 40, no recovery
    #   150 EUR/10 ticks -> initial shakeout to 4-5 companies, then a stable market
    #                       where spawns compensate deaths and cash oscillates
    # Beware of theoretical calibration: late-game profit (~220 EUR/company/tick)
    # is a poor guide, because a young company holds no stock and earns almost nothing.
    operating_costs_enabled: bool = True
    company_operating_cost: float = 150.0
    operating_cost_period_ticks: int = 10

    # --- Dynamic entity creation ---
    dynamic_entity_creation_enabled: bool = True
    new_company_spawn_probability: float = 0.05
    new_supplier_spawn_probability: float = 0.03
    new_company_budget_min: float = 500.0
    new_company_budget_max: float = 2000.0
    new_supplier_stock_min: int = 30
    new_supplier_stock_max: int = 100
    max_companies: int = 30
    max_suppliers: int = 15

    # --- Events (per-type toggles and probabilities) ---
    # Each event type can be independently enabled/disabled and has its own trigger probability.
    # Probability = chance the event fires each tick (0.0 to 1.0).
    max_concurrent_events: int = 2

    event_product_inflation_enabled: bool = True
    event_product_inflation_probability: float = 0.10

    event_category_inflation_enabled: bool = True
    event_category_inflation_probability: float = 0.08

    event_product_stock_drop_enabled: bool = True
    event_product_stock_drop_probability: float = 0.10

    event_category_stock_drop_enabled: bool = True
    event_category_stock_drop_probability: float = 0.08

    event_product_embargo_enabled: bool = True
    event_product_embargo_probability: float = 0.06

    event_category_embargo_enabled: bool = True
    event_category_embargo_probability: float = 0.05

    event_product_unavailability_enabled: bool = True
    event_product_unavailability_probability: float = 0.08

    # Event effect parameters
    inflation_factor_min: float = 1.1
    inflation_factor_max: float = 1.5
    inflation_duration_ticks: int = 5
    stock_drop_rate_min: float = 0.2
    stock_drop_rate_max: float = 0.6
    embargo_duration_ticks: int = 5
    unavailability_duration_ticks: int = 3

    # --- Seed ---
    seed_on_startup_if_empty: bool = True

    # --- Logging ---
    log_level: str = "INFO"


settings = Settings()
