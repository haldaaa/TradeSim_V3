from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.api.schemas.simulation import SimulationLogResponse
from app.persistence.database import get_session
from app.persistence.repositories.simulation_log_repo import SimulationLogRepository
from app.simulation.state import simulation_state

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("", response_model=list[SimulationLogResponse])
def get_logs(limit: int = 50, session: Session = Depends(get_session)):
    """Returns the most recent journal entries for the current run."""
    run_id = simulation_state.current_run_id
    if run_id is None:
        return []  # No run in progress — the journal only shows the current run
    logs = SimulationLogRepository(session).get_recent(limit=limit, run_id=run_id)
    return [
        SimulationLogResponse(
            id=log.id,
            tick_number=log.tick_number,
            level=log.level,
            message=log.message,
            created_at=log.created_at,
        )
        for log in logs
    ]
