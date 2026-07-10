from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.tick import Tick


class TickLogModel(SQLModel, table=True):
    __tablename__ = "tick_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    tick_number: int = Field(index=True)   # unique=True removed: same tick_number can exist across runs
    started_at: datetime
    ended_at: datetime
    active_companies: int
    active_suppliers: int
    b2b_transactions: int
    b2c_transactions: int
    events_triggered: int
    run_id: Optional[int] = Field(default=None, foreign_key="simulation_runs.id", index=True)

    def to_domain(self) -> Tick:
        return Tick(
            id=self.id,
            tick_number=self.tick_number,
            started_at=self.started_at,
            ended_at=self.ended_at,
            active_companies=self.active_companies,
            active_suppliers=self.active_suppliers,
            b2b_transactions=self.b2b_transactions,
            b2c_transactions=self.b2c_transactions,
            events_triggered=self.events_triggered,
            run_id=self.run_id or 0,
        )
