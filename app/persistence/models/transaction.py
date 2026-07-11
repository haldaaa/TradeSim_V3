from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.transaction import Transaction
from app.domain.enums import TransactionType


class TransactionModel(SQLModel, table=True):
    __tablename__ = "transactions"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: TransactionType
    product_id: int = Field(foreign_key="products.id", index=True)
    quantity: int
    unit_price: float
    seller_id: int = Field(index=True)   # supplier_id (B2B) or company_id (B2C)
    buyer_id: int = Field(index=True)    # company_id (B2B) or 0 for customer market (B2C)
    tick_number: int = Field(index=True)
    created_at: datetime = Field(default_factory=utcnow)
    run_id: Optional[int] = Field(default=None, foreign_key="simulation_runs.id", index=True)

    def to_domain(self) -> Transaction:
        return Transaction(
            id=self.id,
            type=self.type,
            product_id=self.product_id,
            quantity=self.quantity,
            unit_price=self.unit_price,
            seller_id=self.seller_id,
            buyer_id=self.buyer_id,
            tick_number=self.tick_number,
            created_at=self.created_at,
            run_id=self.run_id or 0,
        )
