from typing import Optional

from sqlmodel import Session, select

from app.domain.entities.tick import Tick
from app.persistence.models.tick_log import TickLogModel


class TickRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save(self, tick: Tick, run_id: Optional[int] = None) -> Tick:
        model = TickLogModel(
            tick_number=tick.tick_number,
            started_at=tick.started_at,
            ended_at=tick.ended_at,
            active_companies=tick.active_companies,
            active_suppliers=tick.active_suppliers,
            b2b_transactions=tick.b2b_transactions,
            b2c_transactions=tick.b2c_transactions,
            events_triggered=tick.events_triggered,
            run_id=run_id,
        )
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model.to_domain()

    def get_latest(self, run_id: Optional[int] = None) -> Tick | None:
        """Return the most recent tick. If run_id is provided, scoped to that run."""
        stmt = select(TickLogModel)
        if run_id is not None:
            stmt = stmt.where(TickLogModel.run_id == run_id)
        row = self.session.exec(stmt.order_by(TickLogModel.tick_number.desc()).limit(1)).first()
        return row.to_domain() if row else None

    def get_recent(self, limit: int = 20, run_id: Optional[int] = None) -> list[Tick]:
        """Return most recent ticks. If run_id is provided, scoped to that run."""
        stmt = select(TickLogModel)
        if run_id is not None:
            stmt = stmt.where(TickLogModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(TickLogModel.tick_number.desc()).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def get_by_number(self, tick_number: int, run_id: Optional[int] = None) -> Tick | None:
        """One precise tick — the entry point of the exploration pages."""
        stmt = select(TickLogModel).where(TickLogModel.tick_number == tick_number)
        if run_id is not None:
            stmt = stmt.where(TickLogModel.run_id == run_id)
        row = self.session.exec(stmt).first()
        return row.to_domain() if row else None

    def neighbours(self, tick_number: int, run_id: Optional[int] = None) -> tuple[int | None, int | None]:
        """(previous, next) existing tick numbers — used to navigate one tick at a time."""
        def _one(comparison, order):
            stmt = select(TickLogModel.tick_number).where(comparison)
            if run_id is not None:
                stmt = stmt.where(TickLogModel.run_id == run_id)
            return self.session.exec(stmt.order_by(order).limit(1)).first()

        return (
            _one(TickLogModel.tick_number < tick_number, TickLogModel.tick_number.desc()),
            _one(TickLogModel.tick_number > tick_number, TickLogModel.tick_number.asc()),
        )

    def current_tick_number(self, run_id: Optional[int] = None) -> int:
        """Return the latest tick number for the given run (or 0 if none)."""
        latest = self.get_latest(run_id=run_id)
        return latest.tick_number if latest else 0

    def delete_all(self) -> None:
        """Used on full DB wipe (not called in normal flow since Stop preserves history)."""
        rows = self.session.exec(select(TickLogModel)).all()
        for row in rows:
            self.session.delete(row)
        self.session.commit()
