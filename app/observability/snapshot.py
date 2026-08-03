"""
Business snapshot — photographs the state of the market once per tick.

Called at the very end of the tick cycle (engine step 9), never during it:
between two ticks the data is coherent (no company half-paid, no stock
half-updated), and Prometheus can scrape at any moment without touching the DB.

Reads the market, computes the business gauges, feeds them to the metrics
singleton. No writes, no business decisions — pure observation.
"""

from sqlmodel import Session

from app.domain.entities.company import Company
from app.domain.entities.supplier import Supplier
from app.domain.enums import EventType
from app.domain.rules import get_effective_price, is_category_blocked, is_product_blocked
from app.observability.metrics import metrics
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.product_category_repo import ProductCategoryRepository
from app.persistence.repositories.product_repo import ProductRepository


def capture_business_snapshot(
    session: Session,
    companies: list[Company],
    suppliers: list[Supplier],
    tick_duration_ms: float,
    run_id: int | None = None,
) -> None:
    """
    Compute every business gauge and publish it to /metrics.

    companies / suppliers are passed in (already loaded by the engine for the
    tick log) to avoid querying them twice.
    """
    # Active events are re-read here on purpose: events triggered this tick
    # (step 4) and those expired (step 5) must be reflected in the snapshot.
    active_events = EventRepository(session).get_active(run_id=run_id)

    products = ProductRepository(session).get_all(active_only=True)
    category_names = {c.id: c.name for c in ProductCategoryRepository(session).get_all()}

    # --- Money ---
    budget_total = sum(c.budget for c in companies)
    budget_avg = budget_total / len(companies) if companies else 0.0

    # --- Taxation spread across companies ---
    rates = [c.tax_rate for c in companies]
    tax_rate_avg = sum(rates) / len(rates) if rates else 1.0
    tax_rate_max = max(rates) if rates else 1.0
    taxed_above_standard = sum(1 for r in rates if r > 1.0)

    # --- Company inventories ---
    inventory_units = sum(c.total_inventory_units() for c in companies)

    # --- Supplier stock, per category and per product ---
    stock_by_category = {name: 0 for name in category_names.values()}
    stock_per_product: dict[int, int] = {}
    for supplier in suppliers:
        category = category_names.get(supplier.category_id)
        if category is not None:
            stock_by_category[category] += sum(supplier.stock.values())
        for product_id, quantity in supplier.stock.items():
            stock_per_product[product_id] = stock_per_product.get(product_id, 0) + quantity

    # --- Prices, inflation and blocking ---
    price_by_product: dict[str, float] = {}
    base_sum = 0.0
    effective_sum = 0.0
    under_inflation = 0
    blocked = 0
    out_of_stock = 0

    for product in products:
        effective = get_effective_price(product, active_events)
        price_by_product[product.name] = effective
        base_sum += product.base_price
        effective_sum += effective

        if effective > product.base_price:
            under_inflation += 1
        if is_product_blocked(product, active_events) or is_category_blocked(
            product.category_id, active_events
        ):
            blocked += 1
        if stock_per_product.get(product.id, 0) == 0:
            out_of_stock += 1

    price_index = (effective_sum / base_sum * 100) if base_sum else 100.0

    # --- Active events per type (all types listed, so a series exists at zero) ---
    events_active_by_type = {event_type.value: 0 for event_type in EventType}
    for event in active_events:
        key = event.type.value if hasattr(event.type, "value") else str(event.type)
        events_active_by_type[key] = events_active_by_type.get(key, 0) + 1

    # Note: the on/off state of the optional rules is NOT captured here.
    # It describes the configuration, not the market, so it is refreshed by the
    # /metrics endpoint itself — otherwise it would vanish whenever the
    # simulation is stopped.

    metrics.set_business_snapshot(
        budget_total=budget_total,
        budget_avg=budget_avg,
        tax_rate_avg=tax_rate_avg,
        tax_rate_max=tax_rate_max,
        companies_taxed_above_standard=taxed_above_standard,
        inventory_units=inventory_units,
        out_of_stock=out_of_stock,
        under_inflation=under_inflation,
        blocked_products=blocked,
        price_index=price_index,
        tick_duration_ms=tick_duration_ms,
        stock_by_category=stock_by_category,
        price_by_product=price_by_product,
        active_events_by_type=events_active_by_type,
    )
