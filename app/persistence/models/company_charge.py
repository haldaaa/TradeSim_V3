from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

from app.utils import utcnow


class CompanyChargeModel(SQLModel, table=True):
    """
    One row per company per levy — the ledger of what each company paid.

    Deliberately NOT linked to companies by a foreign key, exactly like
    transactions.seller_id / buyer_id: dynamic companies are deleted when a run
    is stopped, and this history must outlive them. `company_name` is
    denormalised for the same reason — a charge stays readable forever.

    `charge_type` leaves room for future money outflows (taxes, storage costs,
    loan interest) without another table.
    """

    __tablename__ = "company_charges"

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(index=True)          # no FK on purpose (see above)
    company_name: str
    charge_type: str = Field(default="operating_costs", index=True)
    # A row explains itself: amount = base_amount x tax_rate. Storing the three
    # values means one can tell later WHY two companies paid different sums,
    # even after the global setting has moved on.
    amount: float
    base_amount: float = Field(default=0.0)
    tax_rate: float = Field(default=1.0)
    tick_number: int = Field(index=True)
    created_at: datetime = Field(default_factory=utcnow)
    run_id: Optional[int] = Field(default=None, foreign_key="simulation_runs.id", index=True)
