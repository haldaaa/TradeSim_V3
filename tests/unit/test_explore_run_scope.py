"""
Unit tests — the exploration pages must always be scoped to one run.

Two runs can both contain a tick numbered 5000. Without a run filter the pages
merge them and silently show a mixture of two games — this happened in practice
and is what these tests guard against.
"""

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.domain.enums import TransactionType
from app.persistence.models.simulation_run import SimulationRunModel  # noqa: F401
from app.persistence.models.tick_log import TickLogModel  # noqa: F401
from app.persistence.models.transaction import TransactionModel  # noqa: F401
from app.persistence.repositories.tick_repo import TickRepository
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.utils import utcnow


@pytest.fixture
def session():
    """In-memory SQLite. simulation_runs is created too: the other two tables
    hold a foreign key to it."""
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(
        engine,
        tables=[
            SimulationRunModel.__table__,
            TickLogModel.__table__,
            TransactionModel.__table__,
        ],
    )
    with Session(engine) as s:
        yield s


def _tick(session, tick_number: int, run_id: int, b2b: int):
    session.add(TickLogModel(
        tick_number=tick_number, started_at=utcnow(), ended_at=utcnow(),
        active_companies=8, active_suppliers=5,
        b2b_transactions=b2b, b2c_transactions=0, events_triggered=0, run_id=run_id,
    ))
    session.commit()


def _transaction(session, tick_number: int, run_id: int):
    session.add(TransactionModel(
        type=TransactionType.B2B, product_id=1, quantity=1, unit_price=8.0,
        seller_id=1, buyer_id=2, tick_number=tick_number,
        created_at=utcnow(), run_id=run_id,
    ))
    session.commit()


# ── Le même numéro de tick dans deux parties ─────────────────────────────────

def test_a_tick_number_can_exist_in_several_runs(session):
    _tick(session, 5000, run_id=15, b2b=15)
    _tick(session, 5000, run_id=23, b2b=24)

    repo = TickRepository(session)
    assert repo.get_by_number(5000, run_id=15).b2b_transactions == 15
    assert repo.get_by_number(5000, run_id=23).b2b_transactions == 24


def test_transactions_are_scoped_to_their_run(session):
    for _ in range(15):
        _transaction(session, 5000, run_id=15)
    for _ in range(24):
        _transaction(session, 5000, run_id=23)

    repo = TransactionRepository(session)
    assert len(repo.get_by_tick(5000, run_id=15)) == 15
    assert len(repo.get_by_tick(5000, run_id=23)) == 24
    # Without a run filter the two games are merged — never do this on a page
    assert len(repo.get_by_tick(5000)) == 39


def test_tick_summary_matches_its_own_transactions(session):
    """The header count and the table must tell the same story."""
    _tick(session, 5000, run_id=23, b2b=24)
    for _ in range(24):
        _transaction(session, 5000, run_id=23)
    for _ in range(15):
        _transaction(session, 5000, run_id=15)   # another game, must not interfere

    tick = TickRepository(session).get_by_number(5000, run_id=23)
    rows = TransactionRepository(session).get_by_tick(5000, run_id=23)
    assert tick.b2b_transactions == len(rows)


def test_an_unknown_tick_returns_nothing(session):
    _tick(session, 5000, run_id=23, b2b=24)
    assert TickRepository(session).get_by_number(999999, run_id=23) is None
    assert TickRepository(session).get_by_number(5000, run_id=99) is None


# ── Navigation entre ticks ───────────────────────────────────────────────────

def test_neighbours_stay_inside_the_run(session):
    for n in (10, 20, 30):
        _tick(session, n, run_id=23, b2b=1)
    _tick(session, 25, run_id=15, b2b=1)      # belongs to another game

    previous, following = TickRepository(session).neighbours(20, run_id=23)
    assert (previous, following) == (10, 30)   # 25 of run 15 is ignored


def test_first_and_last_ticks_have_no_neighbour_on_one_side(session):
    for n in (10, 20):
        _tick(session, n, run_id=23, b2b=1)

    assert TickRepository(session).neighbours(10, run_id=23) == (None, 20)
    assert TickRepository(session).neighbours(20, run_id=23) == (10, None)
