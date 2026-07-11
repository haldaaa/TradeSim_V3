"""
Event definitions — metadata for each of the 7 V1 event types.

Centralises:
- Which events target a product vs a category
- Whether the effect is immediate (stock drop) or ongoing (inflation, embargo)
- Default duration in ticks

Adding a new event type in V2 = add one entry here + one function in effects.py.
"""

from dataclasses import dataclass

from app.domain.enums import EventType


@dataclass(frozen=True)
class EventDefinition:
    event_type: EventType
    targets: str           # "product" or "category"
    is_ongoing: bool       # True = creates an active event record; False = immediate effect
    default_duration: int  # Ticks. Only used when is_ongoing=True.
    description: str
    label_fr: str          # Short French label used in the UI journal


# Registry — one entry per event type
EVENT_REGISTRY: dict[EventType, EventDefinition] = {
    EventType.PRODUCT_INFLATION: EventDefinition(
        event_type=EventType.PRODUCT_INFLATION,
        targets="product",
        is_ongoing=True,
        default_duration=5,
        description="Temporarily inflates the price of a single product",
        label_fr="Inflation produit",
    ),
    EventType.CATEGORY_INFLATION: EventDefinition(
        event_type=EventType.CATEGORY_INFLATION,
        targets="category",
        is_ongoing=True,
        default_duration=5,
        description="Temporarily inflates the price of all products in a category",
        label_fr="Inflation catégorie",
    ),
    EventType.PRODUCT_STOCK_DROP: EventDefinition(
        event_type=EventType.PRODUCT_STOCK_DROP,
        targets="product",
        is_ongoing=False,
        default_duration=0,
        description="Immediately reduces the stock of a product across all suppliers",
        label_fr="Baisse de stock produit",
    ),
    EventType.CATEGORY_STOCK_DROP: EventDefinition(
        event_type=EventType.CATEGORY_STOCK_DROP,
        targets="category",
        is_ongoing=False,
        default_duration=0,
        description="Immediately reduces the stock of all products in a category",
        label_fr="Baisse de stock catégorie",
    ),
    EventType.PRODUCT_EMBARGO: EventDefinition(
        event_type=EventType.PRODUCT_EMBARGO,
        targets="product",
        is_ongoing=True,
        default_duration=5,
        description="Blocks purchase of a single product for N ticks",
        label_fr="Embargo produit",
    ),
    EventType.CATEGORY_EMBARGO: EventDefinition(
        event_type=EventType.CATEGORY_EMBARGO,
        targets="category",
        is_ongoing=True,
        default_duration=5,
        description="Blocks purchase of all products in a category for N ticks",
        label_fr="Embargo catégorie",
    ),
    EventType.PRODUCT_UNAVAILABILITY: EventDefinition(
        event_type=EventType.PRODUCT_UNAVAILABILITY,
        targets="product",
        is_ongoing=True,
        default_duration=3,
        description="Makes a product unavailable for N ticks",
        label_fr="Indisponibilité produit",
    ),
}


def get_definition(event_type: EventType) -> EventDefinition:
    return EVENT_REGISTRY[event_type]


def ongoing_event_types() -> list[EventType]:
    return [et for et, d in EVENT_REGISTRY.items() if d.is_ongoing]


def immediate_event_types() -> list[EventType]:
    return [et for et, d in EVENT_REGISTRY.items() if not d.is_ongoing]
