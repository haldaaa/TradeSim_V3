from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from app.api.schemas.simulation import (
    CompanyChargeResponse,
    CompanyChargeSummaryResponse,
    CompanyResponse,
)
from app.persistence.database import get_session
from app.persistence.models.company import CompanyModel
from app.persistence.repositories.company_charge_repo import CompanyChargeRepository
from app.persistence.repositories.company_repo import CompanyRepository
from app.simulation.state import simulation_state

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("", response_model=list[CompanyResponse])
def list_companies(
    active_only: bool = Query(default=True),
    session: Session = Depends(get_session),
):
    """
    Current state of the companies, tax rate included — the answer to
    "what rate is this company on right now?".

    Their rate history is in the charge ledger: every levy records the rate that
    was applied at that moment (see /companies/{id}/charges).
    """
    companies = CompanyRepository(session).get_all(active_only=active_only)
    models = {
        m.id: m for m in session.exec(select(CompanyModel)).all()
    }
    return [
        CompanyResponse(
            id=c.id,
            name=c.name,
            budget=round(c.budget, 2),
            margin_rate=c.margin_rate,
            tax_rate=c.tax_rate,
            inventory_units=c.total_inventory_units(),
            is_active=c.is_active,
            is_seed=models[c.id].is_seed if c.id in models else True,
        )
        for c in companies
    ]


@router.get("/charges", response_model=list[CompanyChargeSummaryResponse])
def get_charges_summary(
    all_runs: bool = Query(default=False, description="Include every run, not just the current one"),
    session: Session = Depends(get_session),
):
    """
    How much each company has paid, cumulated over the run — biggest payer first.

    Companies that have gone bankrupt (or were deleted when a run was stopped)
    still appear: the ledger keeps their name.
    """
    run_id = None if all_runs else simulation_state.current_run_id
    return CompanyChargeRepository(session).totals_by_company(run_id=run_id)


@router.get("/{company_id}/charges", response_model=list[CompanyChargeResponse])
def get_company_charges(
    company_id: int,
    limit: int = Query(default=100, ge=1, le=1000),
    all_runs: bool = Query(default=False),
    session: Session = Depends(get_session),
):
    """Detail of every charge paid by one company, most recent first."""
    run_id = None if all_runs else simulation_state.current_run_id
    rows = CompanyChargeRepository(session).get_for_company(
        company_id, run_id=run_id, limit=limit,
    )
    return [
        CompanyChargeResponse(
            id=row.id,
            company_id=row.company_id,
            company_name=row.company_name,
            charge_type=row.charge_type,
            amount=row.amount,
            base_amount=row.base_amount,
            tax_rate=row.tax_rate,
            tick_number=row.tick_number,
            created_at=row.created_at,
        )
        for row in rows
    ]
