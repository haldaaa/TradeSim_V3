"""
Domain rules and invariants.

Pure functions — no DB, no I/O, no side effects.
Called by the simulation engine to validate actions before execution.
"""

from app.domain.entities.company import Company
from app.domain.entities.event import Event
from app.domain.entities.product import Product
from app.domain.entities.supplier import Supplier
from app.domain.enums import EventType


# ---------------------------------------------------------------------------
# Taxation invariants
# ---------------------------------------------------------------------------

DEFAULT_TAX_RATE = 1.0   # Every company starts here — everyone pays the same
TAX_RATE_MIN = 0.0       # Full exemption
TAX_RATE_MAX = 5.0       # Five times the standard amount


def clamp_tax_rate(rate: float) -> float:
    """
    Keep a tax rate within business bounds.

    Guards against a mis-tuned event sending a company to an absurd level: the
    value is brought back into range rather than rejected, so an event can never
    fail because of its own intensity.
    """
    return max(TAX_RATE_MIN, min(TAX_RATE_MAX, round(rate, 4)))


# ---------------------------------------------------------------------------
# Purchase invariants
# ---------------------------------------------------------------------------

def can_company_buy(
    company: Company,
    supplier: Supplier,
    product: Product,
    quantity: int,
    unit_price: float,
) -> tuple[bool, str]:
    """
    Returns (True, "") if the purchase is valid, or (False, reason) otherwise.
    All invariants must hold before a B2B transaction is created.
    """
    if not company.is_active:
        return False, f"Company {company.id} is inactive"

    if not supplier.is_active:
        return False, f"Supplier {supplier.id} is inactive"

    if not product.is_active:
        return False, f"Product {product.id} is inactive"

    if quantity <= 0:
        return False, "Quantity must be positive"

    if not company.can_afford(unit_price, quantity):
        return False, (
            f"Company {company.id} cannot afford {quantity}x product {product.id} "
            f"at {unit_price} (budget={company.budget:.2f})"
        )

    if not supplier.has_stock(product.id, quantity):
        return False, (
            f"Supplier {supplier.id} has insufficient stock for product {product.id}: "
            f"requested {quantity}, available {supplier.get_stock(product.id)}"
        )

    if company.total_inventory_units() + quantity > company.inventory_max:
        return False, (
            f"Company {company.id} inventory full "
            f"({company.total_inventory_units()}/{company.inventory_max})"
        )

    return True, ""


def can_customer_buy_from(company: Company, product_id: int, quantity: int) -> tuple[bool, str]:
    """
    Returns (True, "") if the customer market can consume from this company.
    """
    if not company.is_active:
        return False, f"Company {company.id} is inactive"

    if company.get_inventory(product_id) < quantity:
        return False, (
            f"Company {company.id} has insufficient inventory for product {product_id}"
        )

    return True, ""


# ---------------------------------------------------------------------------
# Event / availability checks
# ---------------------------------------------------------------------------

def is_product_blocked(
    product: Product,
    active_events: list[Event],
) -> bool:
    """
    Returns True if the product is under embargo or unavailability.
    Blocked products cannot be bought by companies (B2B).
    """
    blocking_types = {EventType.PRODUCT_EMBARGO, EventType.PRODUCT_UNAVAILABILITY}
    for event in active_events:
        if event.type in blocking_types and event.target_id == product.id:
            return True
    return False


def is_category_blocked(
    category_id: int,
    active_events: list[Event],
) -> bool:
    """
    Returns True if the whole category is under embargo.
    """
    for event in active_events:
        if event.type == EventType.CATEGORY_EMBARGO and event.target_id == category_id:
            return True
    return False


# Event types that aim at a supplier. Read from the event registry rather than
# listed by hand, so declaring one there is enough — nothing to change here.
# Empty today: every V1 event targets a product or a category.
def _supplier_event_types() -> set:
    from app.events.definitions import EVENT_REGISTRY
    return {t for t, d in EVENT_REGISTRY.items() if d.targets == "supplier"}


def get_effective_production(
    supplier: Supplier,
    active_events: list[Event],
) -> int:
    """
    How many units of one product this supplier makes this tick.

    Its stored capacity, weighted by the events currently hitting it — a fire
    or a strike halving output, an investment raising it. The multiplier is
    applied at read time, exactly like inflation on a price: nothing is written,
    so the effect disappears on its own when the event expires, with nothing to
    undo.

    No event targets a supplier yet: today the loop below finds nothing and the
    stored capacity is returned as is. This function is the single place such an
    event will plug into — the engine will not have to change.
    """
    supplier_events = _supplier_event_types()
    factor = 1.0

    for event in active_events:
        if event.type in supplier_events and event.target_id == supplier.id:
            factor *= event.effect_value

    return max(0, int(round(supplier.production_per_tick * factor)))


def get_effective_price(
    product: Product,
    active_events: list[Event],
) -> float:
    """
    Returns the current effective price of a product, accounting for
    any active inflation events. The highest applicable factor wins.
    """
    factor = 1.0

    for event in active_events:
        if event.type == EventType.PRODUCT_INFLATION and event.target_id == product.id:
            factor = max(factor, event.effect_value)
        elif event.type == EventType.CATEGORY_INFLATION and event.target_id == product.category_id:
            factor = max(factor, event.effect_value)

    return round(product.base_price * factor, 2)
