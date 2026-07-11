from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.api.schemas.simulation import SimulationStatusResponse, TickResponse
from app.domain.enums import TransactionType
from app.persistence.database import get_session
from app.persistence.repositories.company_repo import CompanyRepository
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.supplier_repo import SupplierRepository
from app.persistence.repositories.tick_repo import TickRepository
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.simulation.state import simulation_state

router = APIRouter(prefix="/status", tags=["status"])


@router.get("", response_model=SimulationStatusResponse)
def get_status(session: Session = Depends(get_session)):
    run_id = simulation_state.current_run_id

    company_repo = CompanyRepository(session)
    supplier_repo = SupplierRepository(session)
    transaction_repo = TransactionRepository(session)
    event_repo = EventRepository(session)

    return SimulationStatusResponse(
        status=simulation_state.status.value,
        current_tick=simulation_state.current_tick,
        current_run_id=run_id,
        started_at=simulation_state.started_at,
        paused_at=simulation_state.paused_at,
        active_companies=len(company_repo.get_all(active_only=True)),
        active_suppliers=len(supplier_repo.get_all(active_only=True)),
        # The UI shows the CURRENT run only — without a run, totals are zero
        # (full history stays available via /api/transactions and /api/events).
        total_transactions=transaction_repo.count_total(run_id=run_id) if run_id else 0,
        total_events=event_repo.count_active(run_id=run_id) if run_id else 0,
    )


@router.get("/ticks", response_model=list[TickResponse])
def get_recent_ticks(limit: int = 20, session: Session = Depends(get_session)):
    run_id = simulation_state.current_run_id
    ticks = TickRepository(session).get_recent(limit=limit, run_id=run_id)
    return [
        TickResponse(
            tick_number=t.tick_number,
            started_at=t.started_at,
            ended_at=t.ended_at,
            active_companies=t.active_companies,
            active_suppliers=t.active_suppliers,
            b2b_transactions=t.b2b_transactions,
            b2c_transactions=t.b2c_transactions,
            events_triggered=t.events_triggered,
            duration_ms=round((t.ended_at - t.started_at).total_seconds() * 1000, 1),
        )
        for t in ticks
    ]
