from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Field, SQLModel


class SimulationRunModel(SQLModel, table=True):
    """
    One record per simulation run (partie).
    All transactional data (transactions, events, tick_logs, simulation_logs)
    references this table via run_id so that historical data from all parties
    is kept and queryable independently.
    """
    __tablename__ = "simulation_runs"

    id: Optional[int] = Field(default=None, primary_key=True)
    started_at: datetime = Field(default_factory=utcnow)
    stopped_at: Optional[datetime] = Field(default=None)
    tick_count: int = Field(default=0)
