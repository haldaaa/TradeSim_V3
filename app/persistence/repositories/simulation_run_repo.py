from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Session, select

from app.persistence.models.simulation_run import SimulationRunModel


class SimulationRunRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self) -> SimulationRunModel:
        """Create a new simulation run and return it with its assigned ID."""
        run = SimulationRunModel()
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        return run

    def close(self, run_id: int, tick_count: int) -> Optional[SimulationRunModel]:
        """Mark a run as stopped and record its final tick count."""
        run = self.session.get(SimulationRunModel, run_id)
        if run is None:
            return None
        run.stopped_at = utcnow()
        run.tick_count = tick_count
        self.session.add(run)
        self.session.commit()
        self.session.refresh(run)
        return run

    def get_by_id(self, run_id: int) -> Optional[SimulationRunModel]:
        return self.session.get(SimulationRunModel, run_id)

    def get_all(self) -> list[SimulationRunModel]:
        """Return all runs ordered by start date (most recent first)."""
        return self.session.exec(
            select(SimulationRunModel).order_by(SimulationRunModel.started_at.desc())
        ).all()

    def get_latest(self) -> Optional[SimulationRunModel]:
        return self.session.exec(
            select(SimulationRunModel).order_by(SimulationRunModel.started_at.desc()).limit(1)
        ).first()
