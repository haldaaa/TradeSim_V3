from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.api.schemas.simulation import EventResponse
from app.persistence.database import get_session
from app.persistence.repositories.event_repo import EventRepository
from app.simulation.state import simulation_state

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=list[EventResponse])
def get_events(limit: int = 20, session: Session = Depends(get_session)):
    """Return recent events for the current run."""
    run_id = simulation_state.current_run_id
    events = EventRepository(session).get_recent(limit=limit, run_id=run_id)
    return [
        EventResponse(
            id=e.id,
            type=e.type.value,
            target_id=e.target_id,
            effect_value=e.effect_value,
            start_tick=e.start_tick,
            end_tick=e.end_tick,
            is_active=e.is_active,
            created_at=e.created_at,
        )
        for e in events
    ]


@router.get("/active", response_model=list[EventResponse])
def get_active_events(session: Session = Depends(get_session)):
    """Return currently active events for the current run."""
    run_id = simulation_state.current_run_id
    events = EventRepository(session).get_active(run_id=run_id)
    return [
        EventResponse(
            id=e.id,
            type=e.type.value,
            target_id=e.target_id,
            effect_value=e.effect_value,
            start_tick=e.start_tick,
            end_tick=e.end_tick,
            is_active=e.is_active,
            created_at=e.created_at,
        )
        for e in events
    ]
