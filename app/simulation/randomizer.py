"""
Randomizer — all random decisions pass through here.

Pure functions, no side effects.
Each function maps directly to a business decision in the tick cycle.
"""

import random

from app.config.settings import settings


def should_company_buy() -> bool:
    """Roll the dice: does this company decide to buy this tick?"""
    return random.random() < settings.company_purchase_probability


def how_many_products_to_buy() -> int:
    """How many different products does the company buy in one decision?"""
    return random.randint(1, settings.company_purchase_products_max)


def how_many_units_to_buy() -> int:
    """How many units of a single product?"""
    return random.randint(
        settings.company_purchase_quantity_min,
        settings.company_purchase_quantity_max,
    )


def customer_consumption_rate() -> float:
    """What fraction of available company inventory does the market consume?"""
    return random.uniform(
        settings.customer_consumption_rate_min,
        settings.customer_consumption_rate_max,
    )


def should_spawn_company() -> bool:
    return (
        settings.dynamic_entity_creation_enabled
        and random.random() < settings.new_company_spawn_probability
    )


def should_spawn_supplier() -> bool:
    return (
        settings.dynamic_entity_creation_enabled
        and random.random() < settings.new_supplier_spawn_probability
    )


def should_spawn_product() -> bool:
    return (
        settings.dynamic_entity_creation_enabled
        and random.random() < settings.new_product_spawn_probability
    )


def new_company_budget() -> float:
    return round(random.uniform(
        settings.new_company_budget_min,
        settings.new_company_budget_max,
    ), 2)


def new_company_margin() -> float:
    return round(random.uniform(
        settings.company_margin_min,
        settings.company_margin_max,
    ), 4)


def new_supplier_stock() -> int:
    return random.randint(
        settings.new_supplier_stock_min,
        settings.new_supplier_stock_max,
    )


def should_trigger_event_type(probability: float) -> bool:
    """Roll the dice for a specific event type using its configured probability."""
    return random.random() < probability


def inflation_factor() -> float:
    return round(random.uniform(
        settings.inflation_factor_min,
        settings.inflation_factor_max,
    ), 2)


def stock_drop_rate() -> float:
    return round(random.uniform(
        settings.stock_drop_rate_min,
        settings.stock_drop_rate_max,
    ), 2)
