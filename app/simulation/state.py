"""
Simulation state — singleton held in memory.

This is the single source of truth for the current runtime status of the simulation.
It is NOT persisted (intentional) — tick history lives in the DB.
"""

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.enums import SimulationStatus
from app.utils import utcnow


@dataclass
class SimulationState:
    status: SimulationStatus = SimulationStatus.IDLE
    current_tick: int = 0
    current_run_id: int | None = None   # Set when a run starts, cleared on stop
    started_at: datetime | None = None
    paused_at: datetime | None = None

    def start(self) -> None:
        if self.status in (SimulationStatus.IDLE, SimulationStatus.STOPPED):
            self.current_tick = 0
        self.status = SimulationStatus.RUNNING
        self.started_at = utcnow()
        self.paused_at = None

    def pause(self) -> None:
        if self.status == SimulationStatus.RUNNING:
            self.status = SimulationStatus.PAUSED
            self.paused_at = utcnow()

    def resume(self) -> None:
        if self.status == SimulationStatus.PAUSED:
            self.status = SimulationStatus.RUNNING
            self.paused_at = None

    def stop(self) -> None:
        self.status = SimulationStatus.STOPPED
        self.current_tick = 0
        self.current_run_id = None
        self.started_at = None
        self.paused_at = None

    def increment_tick(self) -> int:
        self.current_tick += 1
        return self.current_tick

    def is_running(self) -> bool:
        return self.status == SimulationStatus.RUNNING

    def to_dict(self) -> dict:
        return {
            "status": self.status.value,
            "current_tick": self.current_tick,
            "current_run_id": self.current_run_id,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "paused_at": self.paused_at.isoformat() if self.paused_at else None,
        }


# Global singleton — imported wherever the current state is needed
simulation_state = SimulationState()
