from typing import Optional

from sqlmodel import Session, select

from app.domain.entities.event import Event
from app.persistence.models.event import EventModel


class EventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save(self, event: Event, run_id: Optional[int] = None) -> Event:
        model = EventModel(
            type=event.type,
            target_id=event.target_id,
            effect_value=event.effect_value,
            start_tick=event.start_tick,
            end_tick=event.end_tick,
            is_active=event.is_active,
            created_at=event.created_at,
            run_id=run_id,
        )
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model.to_domain()

    def get_active(self, run_id: Optional[int] = None) -> list[Event]:
        """Return active events. If run_id is provided, filters to that run only."""
        stmt = select(EventModel).where(EventModel.is_active == True)  # noqa: E712
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        rows = self.session.exec(stmt).all()
        return [r.to_domain() for r in rows]

    def get_recent(self, limit: int = 20, run_id: Optional[int] = None) -> list[Event]:
        """Return most recent events. If run_id is provided, filters to that run only."""
        stmt = select(EventModel)
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(EventModel.created_at.desc()).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def get_by_start_tick(self, tick_number: int, run_id: Optional[int] = None) -> list[Event]:
        """Events triggered on this precise tick."""
        stmt = select(EventModel).where(EventModel.start_tick == tick_number)
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        return [r.to_domain() for r in self.session.exec(stmt).all()]

    def get_active_at_tick(self, tick_number: int, run_id: Optional[int] = None) -> list[Event]:
        """Events that were in force during this tick — started before, not yet expired."""
        stmt = (
            select(EventModel)
            .where(EventModel.start_tick <= tick_number)
            .where(EventModel.end_tick >= tick_number)
        )
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        return [r.to_domain() for r in self.session.exec(stmt).all()]

    def get_by_target(
        self,
        target_id: int,
        event_types: list,
        run_id: Optional[int] = None,
        limit: int = 50,
    ) -> list[Event]:
        """
        Events that hit one target, most recent first.

        The caller passes the types to look at, because what a target_id means
        depends on the type: a product id for product events, a category id for
        category ones. That mapping lives in `app/events/definitions.py` — the
        single source of truth — and this layer stays unaware of it.
        """
        if not event_types:
            return []
        stmt = (
            select(EventModel)
            .where(EventModel.target_id == target_id)
            .where(EventModel.type.in_(event_types))  # noqa: E501
        )
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(EventModel.start_tick.desc()).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def deactivate_expired(self, current_tick: int, run_id: Optional[int] = None) -> int:
        """Mark events as inactive when their end_tick is reached. Returns count."""
        stmt = (
            select(EventModel)
            .where(EventModel.is_active == True)  # noqa: E712
            .where(EventModel.end_tick <= current_tick)
        )
        if run_id is not None:
            stmt = stmt.where(EventModel.run_id == run_id)
        rows = self.session.exec(stmt).all()
        for row in rows:
            row.is_active = False
            self.session.add(row)
        self.session.commit()
        return len(rows)

    def deactivate_all_for_run(self, run_id: int) -> int:
        """Deactivate all active events for a run (called on Stop to prevent bleed-through)."""
        rows = self.session.exec(
            select(EventModel)
            .where(EventModel.run_id == run_id)
            .where(EventModel.is_active == True)  # noqa: E712
        ).all()
        for row in rows:
            row.is_active = False
            self.session.add(row)
        self.session.commit()
        return len(rows)

    def count_active(self, run_id: Optional[int] = None) -> int:
        return len(self.get_active(run_id=run_id))

    def delete_all(self) -> None:
        """Used on full DB wipe (not called in normal flow since Stop preserves history)."""
        rows = self.session.exec(select(EventModel)).all()
        for row in rows:
            self.session.delete(row)
        self.session.commit()
