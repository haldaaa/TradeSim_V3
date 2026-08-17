from datetime import datetime

from app.utils import utcnow
from typing import Optional

from sqlmodel import Session, select

from app.persistence.models.simulation_log import SimulationLogModel


class SimulationLogRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(
        self,
        tick_number: int,
        level: str,
        message: str,
        run_id: Optional[int] = None,
    ) -> None:
        self.session.add(SimulationLogModel(
            tick_number=tick_number,
            level=level,
            message=message,
            created_at=utcnow(),
            run_id=run_id,
        ))
        self.session.commit()

    def get_recent(self, limit: int = 50, run_id: Optional[int] = None) -> list[SimulationLogModel]:
        """Return most recent logs. If run_id is provided, scoped to that run."""
        stmt = select(SimulationLogModel)
        if run_id is not None:
            stmt = stmt.where(SimulationLogModel.run_id == run_id)
        return self.session.exec(
            stmt.order_by(SimulationLogModel.created_at.desc()).limit(limit)
        ).all()

    def get_by_tick(self, tick_number: int, run_id: Optional[int] = None) -> list[SimulationLogModel]:
        """Journal lines written during this tick, oldest first (reading order)."""
        stmt = select(SimulationLogModel).where(SimulationLogModel.tick_number == tick_number)
        if run_id is not None:
            stmt = stmt.where(SimulationLogModel.run_id == run_id)
        return list(self.session.exec(stmt.order_by(SimulationLogModel.id)).all())

    def delete_all(self) -> None:
        """Used on full DB wipe (not called in normal flow since Stop preserves history)."""
        rows = self.session.exec(select(SimulationLogModel)).all()
        for row in rows:
            self.session.delete(row)
        self.session.commit()
