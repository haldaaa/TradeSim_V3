from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from app.api.schemas.simulation import TransactionResponse
from app.persistence.database import get_session
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.simulation.state import simulation_state

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=list[TransactionResponse])
def get_transactions(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
):
    """
    Return recent transactions for the current run, newest first.
    Use `limit` and `offset` for pagination.
    """
    run_id = simulation_state.current_run_id
    transactions = TransactionRepository(session).get_recent(
        limit=limit, offset=offset, run_id=run_id,
    )
    return [
        TransactionResponse(
            id=t.id,
            type=t.type.value,
            product_id=t.product_id,
            quantity=t.quantity,
            unit_price=t.unit_price,
            total_price=t.total_price,
            seller_id=t.seller_id,
            buyer_id=t.buyer_id,
            tick_number=t.tick_number,
            created_at=t.created_at,
        )
        for t in transactions
    ]
