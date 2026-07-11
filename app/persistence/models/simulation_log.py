from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Field, SQLModel


class SimulationLogModel(SQLModel, table=True):
    __tablename__ = "simulation_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    tick_number: int = Field(index=True)
    level: str = Field(default="info")   # "info" | "warning" | "error"
    message: str                          # Human-readable, displayed in the UI journal
    created_at: datetime = Field(default_factory=utcnow)
    run_id: Optional[int] = Field(default=None, foreign_key="simulation_runs.id", index=True)
