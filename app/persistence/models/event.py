from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.event import Event
from app.domain.enums import EventType


class EventModel(SQLModel, table=True):
    __tablename__ = "events"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: EventType
    target_id: int = Field(index=True)   # product_id or category_id
    effect_value: float
    start_tick: int = Field(index=True)
    end_tick: int
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow)
    run_id: Optional[int] = Field(default=None, foreign_key="simulation_runs.id", index=True)

    def to_domain(self) -> Event:
        return Event(
            id=self.id,
            type=self.type,
            target_id=self.target_id,
            effect_value=self.effect_value,
            start_tick=self.start_tick,
            end_tick=self.end_tick,
            is_active=self.is_active,
            created_at=self.created_at,
            run_id=self.run_id or 0,
        )
