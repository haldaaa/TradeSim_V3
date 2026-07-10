from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import TransactionType


@dataclass
class Transaction:
    id: int
    type: TransactionType
    product_id: int
    quantity: int
    unit_price: float          # Effective price at time of transaction (may differ from base_price)
    seller_id: int             # supplier_id for B2B, company_id for B2C
    buyer_id: int              # company_id for B2B, 0 (customer market) for B2C
    tick_number: int
    created_at: datetime
    run_id: int = 0            # References simulation_runs.id — 0 for legacy records

    @property
    def total_price(self) -> float:
        return round(self.unit_price * self.quantity, 2)

    def __repr__(self) -> str:
        return (
            f"Transaction(id={self.id}, type={self.type}, "
            f"product_id={self.product_id}, qty={self.quantity}, "
            f"total={self.total_price})"
        )
