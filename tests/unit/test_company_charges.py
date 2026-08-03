"""Unit tests — the per-company charge ledger (company_charges)."""

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.persistence.models.company_charge import CompanyChargeModel  # noqa: F401
from app.persistence.models.simulation_run import SimulationRunModel  # noqa: F401
from app.persistence.repositories.company_charge_repo import CompanyChargeRepository


@pytest.fixture
def session():
    """In-memory SQLite — the ledger uses no PostgreSQL-specific feature."""
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine, tables=[CompanyChargeModel.__table__])
    with Session(engine) as s:
        yield s


@pytest.fixture
def repo(session):
    return CompanyChargeRepository(session)


def _charge(company_id: int, name: str, amount: float, base: float = 150.0, rate: float = 1.0):
    return {
        "company_id": company_id,
        "company_name": name,
        "amount": amount,
        "base_amount": base,
        "tax_rate": rate,
    }


def test_add_many_writes_one_row_per_company(repo):
    written = repo.add_many(
        [_charge(1, "Gala Store", 150.0), _charge(2, "Kora Ventures", 150.0)],
        tick_number=10, run_id=7,
    )
    assert written == 2
    assert repo.total_for_company(1, run_id=7) == 150.0


def test_add_many_on_empty_list_is_a_no_op(repo):
    assert repo.add_many([], tick_number=10, run_id=7) == 0


def test_total_accumulates_over_several_levies(repo):
    for tick in (10, 20, 30):
        repo.add_many([_charge(1, "Gala Store", 150.0)], tick_number=tick, run_id=7)
    assert repo.total_for_company(1, run_id=7) == 450.0


def test_summary_ranks_companies_by_amount_paid(repo):
    repo.add_many([_charge(1, "Gala Store", 150.0), _charge(2, "Kora Ventures", 150.0)],
                  tick_number=10, run_id=7)
    repo.add_many([_charge(1, "Gala Store", 150.0)], tick_number=20, run_id=7)

    summary = repo.totals_by_company(run_id=7)

    assert [row["company_name"] for row in summary] == ["Gala Store", "Kora Ventures"]
    top = summary[0]
    assert top["total_paid"] == 300.0
    assert top["charges_count"] == 2
    assert (top["first_tick"], top["last_tick"]) == (10, 20)


def test_runs_are_isolated(repo):
    repo.add_many([_charge(1, "Gala Store", 150.0)], tick_number=10, run_id=7)
    repo.add_many([_charge(1, "Gala Store", 999.0)], tick_number=10, run_id=8)

    assert repo.total_for_company(1, run_id=7) == 150.0
    assert repo.total_for_company(1, run_id=8) == 999.0
    assert repo.total_for_company(1) == 1149.0          # every run combined


def test_history_survives_a_deleted_company(repo):
    """
    Dynamic companies are deleted on Stop. The ledger keeps no foreign key and
    stores the name, so what they paid stays readable afterwards.
    """
    repo.add_many([_charge(42, "Éphémère SARL", 150.0)], tick_number=10, run_id=7)
    # The company row would be gone by now — the ledger is unaffected.
    summary = repo.totals_by_company(run_id=7)
    assert summary[0]["company_name"] == "Éphémère SARL"
    assert summary[0]["total_paid"] == 150.0


def test_detail_is_returned_most_recent_first(repo):
    for tick in (10, 20, 30):
        repo.add_many([_charge(1, "Gala Store", 150.0)], tick_number=tick, run_id=7)

    rows = repo.get_for_company(1, run_id=7)

    assert [r.tick_number for r in rows] == [30, 20, 10]
    assert all(r.charge_type == "operating_costs" for r in rows)


def test_total_for_a_company_with_no_charge_is_zero(repo):
    assert repo.total_for_company(999, run_id=7) == 0.0


def test_a_row_explains_its_own_amount(repo):
    """amount = base_amount x tax_rate — readable long after the settings moved."""
    repo.add_many(
        [_charge(1, "Taxed Corp", 270.0, base=150.0, rate=1.8)],
        tick_number=10, run_id=7,
    )
    row = repo.get_for_company(1, run_id=7)[0]
    assert (row.base_amount, row.tax_rate, row.amount) == (150.0, 1.8, 270.0)
    assert row.amount == round(row.base_amount * row.tax_rate, 2)


def test_companies_with_different_rates_pay_different_amounts(repo):
    repo.add_many(
        [
            _charge(1, "Standard SARL", 150.0, base=150.0, rate=1.0),
            _charge(2, "Taxed Corp", 300.0, base=150.0, rate=2.0),
        ],
        tick_number=10, run_id=7,
    )
    summary = repo.totals_by_company(run_id=7)
    assert summary[0]["company_name"] == "Taxed Corp"      # biggest payer first
    assert summary[0]["total_paid"] == 300.0
    assert summary[1]["total_paid"] == 150.0
