from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import EventType


@dataclass
class Event:
    id: int
    type: EventType
    target_id: int             # product_id or category_id depending on type
    effect_value: float        # Inflation factor (e.g. 1.3), drop rate (e.g. 0.4), etc.
    start_tick: int
    end_tick: int              # Tick at which the effect expires (exclusive)
    created_at: datetime
    is_active: bool = True
    run_id: int = 0            # References simulation_runs.id — 0 for legacy records

    def is_expired(self, current_tick: int) -> bool:
        return current_tick >= self.end_tick

    def __repr__(self) -> str:
        return (
            f"Event(id={self.id}, type={self.type}, "
            f"target_id={self.target_id}, ticks={self.start_tick}-{self.end_tick})"
        )
