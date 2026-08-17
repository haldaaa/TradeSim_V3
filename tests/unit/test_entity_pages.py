"""
Unit tests — the entity pages (transaction, company, product).

Two things matter here and neither is visible on screen:

1. The aggregates are computed by the database. A page that counted rows in
   Python would still show the right number while quietly loading millions of
   objects — these tests pin the results, `test_reads.py` pins the volume.
2. A page never leaks another run's data. Same guard as the tick pages.
"""

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.domain.enums import TransactionType
from app.persistence.models.company_charge import CompanyChargeModel
from app.persistence.models.simulation_run import SimulationRunModel  # noqa: F401
from app.persistence.models.transaction import TransactionModel
from app.persistence.repositories.company_charge_repo import CompanyChargeRepository
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.utils import utcnow
from app.web import presenters
from app.web.presenters import (
    money as _money,
    pagination as _pagination,
    quantity as _quantity,
    transaction_rows as _transaction_rows,
)

COMPANY = 7
OTHER_COMPANY = 8
PRODUCT = 5
RUN = 26
OTHER_RUN = 15


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(
        engine,
        tables=[
            SimulationRunModel.__table__,
            TransactionModel.__table__,
            CompanyChargeModel.__table__,
        ],
    )
    with Session(engine) as s:
        yield s


def _buy(session, *, company=COMPANY, product=PRODUCT, quantity=10,
         price=400.0, tick=100, run_id=RUN):
    """A company buying from a supplier."""
    session.add(TransactionModel(
        type=TransactionType.B2B, product_id=product, quantity=quantity,
        unit_price=price, seller_id=1, buyer_id=company,
        tick_number=tick, created_at=utcnow(), run_id=run_id,
    ))
    session.commit()


def _sell(session, *, company=COMPANY, product=PRODUCT, quantity=1,
          price=535.52, tick=100, run_id=RUN):
    """A company selling to the customer market."""
    session.add(TransactionModel(
        type=TransactionType.B2C, product_id=product, quantity=quantity,
        unit_price=price, seller_id=company, buyer_id=0,
        tick_number=tick, created_at=utcnow(), run_id=run_id,
    ))
    session.commit()


# ── Ce qu'une entreprise a fait ──────────────────────────────────────────────

def test_a_company_summary_separates_the_two_sides(session):
    _buy(session, quantity=10, price=400.0)      # 4 000 € dépensés
    _buy(session, quantity=5, price=400.0)       # 2 000 € dépensés
    _sell(session, quantity=2, price=500.0)      # 1 000 € encaissés

    repo = TransactionRepository(session)
    purchases = repo.summary_for_company(COMPANY, "buyer")
    sales = repo.summary_for_company(COMPANY, "seller")

    assert purchases == {"count": 2, "units": 15, "amount": 6000.0}
    assert sales == {"count": 1, "units": 2, "amount": 1000.0}


def test_a_company_never_sees_another_company_figures(session):
    _buy(session, company=COMPANY, quantity=10)
    _buy(session, company=OTHER_COMPANY, quantity=99)

    summary = TransactionRepository(session).summary_for_company(COMPANY, "buyer")
    assert summary["units"] == 10


def test_a_company_never_sees_another_run(session):
    _buy(session, quantity=10, run_id=RUN)
    _buy(session, quantity=99, run_id=OTHER_RUN)

    repo = TransactionRepository(session)
    assert repo.summary_for_company(COMPANY, "buyer", run_id=RUN)["units"] == 10
    assert repo.summary_for_company(COMPANY, "buyer", run_id=OTHER_RUN)["units"] == 99


def test_movements_mix_purchases_and_sales_most_recent_first(session):
    _buy(session, tick=10)
    _sell(session, tick=30)
    _buy(session, tick=20)

    movements = TransactionRepository(session).get_movements_for_company(COMPANY, run_id=RUN)
    assert [m.tick_number for m in movements] == [30, 20, 10]


def test_a_sale_by_someone_else_is_not_my_movement(session):
    """A company is the buyer of its purchases and the seller of its sales —
    never the other way round, or the statement would count strangers' trades."""
    _sell(session, company=OTHER_COMPANY, tick=10)

    movements = TransactionRepository(session).get_movements_for_company(COMPANY, run_id=RUN)
    assert movements == []


# ── Ce qu'un produit a vécu ──────────────────────────────────────────────────

def test_a_product_summary_reports_the_price_range(session):
    _buy(session, quantity=1, price=400.0)       # prix de base
    _buy(session, quantity=1, price=588.0)       # sous inflation
    _sell(session, quantity=1, price=535.52)

    summary = TransactionRepository(session).summary_for_product(PRODUCT, run_id=RUN)

    assert summary["purchases"]["price_min"] == 400.0
    assert summary["purchases"]["price_max"] == 588.0
    assert summary["sales"]["count"] == 1


def test_a_product_never_touched_reports_empty_rather_than_crashing(session):
    summary = TransactionRepository(session).summary_for_product(999, run_id=RUN)
    assert summary["purchases"] == {
        "count": 0, "units": 0, "amount": 0.0, "price_min": None, "price_max": None
    }


def test_who_handled_a_product_is_ranked_by_volume(session):
    _buy(session, company=COMPANY, quantity=109)
    _buy(session, company=OTHER_COMPANY, quantity=101)
    _sell(session, company=OTHER_COMPANY, quantity=96)

    rankings = TransactionRepository(session).companies_for_product(PRODUCT, run_id=RUN)

    assert [b["company_id"] for b in rankings["buyers"]] == [COMPANY, OTHER_COMPANY]
    assert rankings["buyers"][0]["units"] == 109
    assert [s["company_id"] for s in rankings["sellers"]] == [OTHER_COMPANY]


# ── Les charges ──────────────────────────────────────────────────────────────

def test_the_charge_count_is_the_real_one_not_the_displayed_one(session):
    """The page shows the last 20 levies but must state the true total."""
    for tick in range(0, 250, 10):
        session.add(CompanyChargeModel(
            company_id=COMPANY, company_name="Mira Corp", charge_type="operating_costs",
            amount=150.0, base_amount=150.0, tax_rate=1.0, tick_number=tick, run_id=RUN,
        ))
    session.commit()

    repo = CompanyChargeRepository(session)
    summary = repo.summary_for_company(COMPANY, run_id=RUN)

    assert summary["count"] == 25
    assert summary["total"] == 3750.0
    assert len(repo.get_for_company(COMPANY, run_id=RUN, limit=20)) == 20


# ── Mise en forme partagée ───────────────────────────────────────────────────

def test_a_transaction_reads_the_same_from_every_page(session):
    names = {
        "companies": {COMPANY: "Mira Corp"},
        "suppliers": {1: "Quartz Logistics"},
        "products": {PRODUCT: "Smartphone"},
    }
    _buy(session, quantity=2, price=400.0)
    _sell(session, quantity=1, price=535.52)
    rows = _transaction_rows(
        TransactionRepository(session).get_movements_for_company(COMPANY, run_id=RUN), names
    )

    sale, purchase = rows[0], rows[1]
    assert purchase["is_purchase"] and purchase["counterparty"] == "Quartz Logistics"
    assert purchase["total"] == 800.0
    # On a sale the counterparty is the abstract market: no id, so no dead link
    assert not sale["is_purchase"] and sale["counterparty_id"] is None
    assert sale["company"] == "Mira Corp"


def test_a_deleted_company_gets_no_link(session):
    """Dynamic companies are deleted when a game stops; their transactions stay.
    A page must not offer a link to a page that no longer exists."""
    names = {"companies": {}, "suppliers": {1: "Quartz Logistics"}, "products": {}}
    _buy(session)

    row = _transaction_rows(
        TransactionRepository(session).get_movements_for_company(COMPANY, run_id=RUN), names
    )[0]

    assert row["company_known"] is False
    assert row["company"] == "entreprise supprimée"


# ── Séries et courbes ────────────────────────────────────────────────────────

def test_a_long_game_is_sliced_into_a_drawable_number_of_groups():
    first, size, count = presenters.bucket_plan(1, 19000, points=60)
    assert (first, size) == (1, 317)
    assert count <= 60

    # Une partie courte garde un point par tick
    assert presenters.bucket_plan(1, 40, points=60) == (1, 1, 40)

    # Rien à tracer
    assert presenters.bucket_plan(None, None) is None


def test_a_group_without_data_breaks_the_line_but_not_the_total():
    """A price has no meaning when nothing traded — the line must break.
    A cash flow of zero is a real value the running total has to keep."""
    prices = presenters.to_points({0: 400.0, 2: 420.0}, 1, 10, 3)
    assert prices == [(1, 400.0), (11, None), (21, 420.0)]

    flows = presenters.to_points({0: 100.0, 2: -50.0}, 1, 10, 3, default=0.0)
    assert flows == [(1, 100.0), (11, 0.0), (21, -50.0)]


def test_a_running_total_accumulates():
    assert presenters.cumulative([10.0, -3.0, 5.0]) == [10.0, 7.0, 12.0]
    assert presenters.cumulative([]) == []


def test_the_price_series_averages_each_group(session):
    _buy(session, tick=0, price=400.0)
    _buy(session, tick=1, price=600.0)      # même groupe que le précédent
    _buy(session, tick=20, price=500.0)
    _sell(session, tick=0, price=550.0)

    series = TransactionRepository(session).price_series_for_product(
        PRODUCT, first_tick=0, bucket_size=10, run_id=RUN
    )

    assert series["purchases"] == {0: 500.0, 2: 500.0}   # (400+600)/2, puis 500
    assert series["sales"] == {0: 550.0}


def test_the_cash_flow_counts_sales_positive_and_purchases_negative(session):
    _sell(session, tick=0, quantity=2, price=100.0)      # + 200
    _buy(session, tick=1, quantity=1, price=50.0)        # −  50
    _buy(session, tick=20, quantity=1, price=30.0)       # −  30, autre groupe

    flows = TransactionRepository(session).trade_flow_for_company(
        COMPANY, first_tick=0, bucket_size=10, run_id=RUN
    )

    assert flows == {0: 150.0, 2: -30.0}


def test_a_chart_needs_at_least_two_points():
    """One point is not a curve — the page must be able to skip the block."""
    one = [{"label": "x", "color": "red", "points": [(1, 10.0)]}]
    assert presenters.line_chart(one) is None
    assert presenters.line_chart([{"label": "x", "color": "red", "points": []}]) is None


def test_a_chart_draws_one_polyline_per_unbroken_stretch():
    series = [{
        "label": "Prix", "color": "var(--w-supplier)",
        "points": [(1, 10.0), (2, 12.0), (3, None), (4, 20.0), (5, 22.0)],
    }]
    svg = str(presenters.line_chart(series))

    # Deux segments : la coupure ne doit pas être franchie par un trait
    assert svg.count("<polyline") == 2
    assert "var(--w-supplier)" in svg
    assert "#1" in svg and "#5" in svg          # bornes de l'axe des ticks


def test_an_isolated_measurement_is_still_drawn():
    """A lone point between two gaps cannot form a segment. Drawing nothing
    would make the data vanish without a word — it becomes a dot instead."""
    series = [{
        "label": "Prix", "color": "var(--w-supplier)",
        "points": [(1, 10.0), (2, None), (3, 30.0), (4, None), (5, 20.0), (6, 21.0)],
    }]
    svg = str(presenters.line_chart(series))

    assert svg.count("<circle") == 2       # les ticks 1 et 3, seuls
    assert svg.count("<polyline") == 1     # le couple 5-6


def test_a_result_chart_always_shows_the_break_even_line():
    points = [(1, -500.0), (2, 200.0), (3, 900.0)]
    svg = str(presenters.company_result_chart(points))
    assert "chart-zero" in svg


def test_pagination_stays_inside_the_valid_range():
    assert _pagination(1, total=0)["pages"] == 1          # jamais zéro page
    assert _pagination(1, total=120)["pages"] == 3        # 50 par page
    assert _pagination(99, total=120)["page"] == 3        # au-delà → dernière
    assert _pagination(-4, total=120)["page"] == 1        # en deçà → première
    assert _pagination(2, total=120)["offset"] == 50
    assert _pagination(3, total=120) == {
        "page": 3, "pages": 3, "total": 120, "offset": 100, "size": 50,
        "has_previous": True, "has_next": False,
    }


def test_amounts_are_written_in_french():
    """
    Espaces insécables, et pas décoratives : l'espace fine (U+202F) sépare les
    milliers, l'espace insécable (U+00A0) colle le « € » au nombre pour qu'il
    ne parte jamais seul à la ligne suivante.
    """
    assert _money(103960.3) == "103 960,30 €"
    assert _money(0) == "0,00 €"
    assert _money(-150) == "-150,00 €"
    assert _quantity(2429152) == "2 429 152"

    # Aucune espace ordinaire ne doit subsister : elle autoriserait une coupure
    assert " " not in _money(103960.3)
