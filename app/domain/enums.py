from enum import Enum


class TransactionType(str, Enum):
    B2B = "b2b"  # Supplier → Company
    B2C = "b2c"  # Company → Customer market


class EventType(str, Enum):
    PRODUCT_INFLATION = "product_inflation"
    CATEGORY_INFLATION = "category_inflation"
    PRODUCT_STOCK_DROP = "product_stock_drop"
    CATEGORY_STOCK_DROP = "category_stock_drop"
    PRODUCT_EMBARGO = "product_embargo"
    CATEGORY_EMBARGO = "category_embargo"
    PRODUCT_UNAVAILABILITY = "product_unavailability"


class SimulationStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
