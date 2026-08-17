from typing import Optional

from sqlalchemy import Integer, cast
from sqlmodel import Session, func, select

from app.domain.entities.transaction import Transaction
from app.domain.enums import TransactionType
from app.persistence.models.transaction import TransactionModel


class TransactionRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save(self, transaction: Transaction, run_id: Optional[int] = None) -> Transaction:
        model = TransactionModel(
            type=transaction.type,
            product_id=transaction.product_id,
            quantity=transaction.quantity,
            unit_price=transaction.unit_price,
            seller_id=transaction.seller_id,
            buyer_id=transaction.buyer_id,
            tick_number=transaction.tick_number,
            created_at=transaction.created_at,
            run_id=run_id,
        )
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model.to_domain()

    def get_recent(self, limit: int = 50, offset: int = 0, run_id: Optional[int] = None) -> list[Transaction]:
        """Return most recent transactions. If run_id is provided, filters to that run only."""
        stmt = select(TransactionModel)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(TransactionModel.created_at.desc()).offset(offset).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def get_by_tick(self, tick_number: int, run_id: Optional[int] = None) -> list[Transaction]:
        stmt = select(TransactionModel).where(TransactionModel.tick_number == tick_number)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        rows = self.session.exec(stmt).all()
        return [r.to_domain() for r in rows]

    def count_total(self, run_id: Optional[int] = None) -> int:
        """
        Counted by the database, not in Python. The previous version loaded every
        matching row into memory just to measure its length — on a long game that
        means millions of objects, on an endpoint the dashboard polls every 3 s.
        """
        stmt = select(func.count(TransactionModel.id))
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return self.session.exec(stmt).one() or 0

    def count_by_type(self, transaction_type: TransactionType, run_id: Optional[int] = None) -> int:
        stmt = select(func.count(TransactionModel.id)).where(
            TransactionModel.type == transaction_type
        )
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return self.session.exec(stmt).one() or 0

    # ------------------------------------------------------------------
    # Reads for the exploration pages
    # ------------------------------------------------------------------

    def get_by_id(self, transaction_id: int, run_id: Optional[int] = None) -> Transaction | None:
        row = self.session.get(TransactionModel, transaction_id)
        if row is None or (run_id is not None and row.run_id != run_id):
            return None
        return row.to_domain()

    def _company_side(self, company_id: int, role: str):
        """B2B purchases are made as buyer; B2C sales are made as seller."""
        if role == "buyer":
            return (TransactionModel.buyer_id == company_id) & (
                TransactionModel.type == TransactionType.B2B
            )
        return (TransactionModel.seller_id == company_id) & (
            TransactionModel.type == TransactionType.B2C
        )

    def get_movements_for_company(
        self, company_id: int, limit: int = 50, offset: int = 0, run_id: Optional[int] = None,
    ) -> list[Transaction]:
        """
        A page of everything a company did — purchases and sales in one stream,
        most recent first. A single list rather than two keeps the page (and its
        pagination) simple, and reads like an account statement.
        """
        stmt = select(TransactionModel).where(
            self._company_side(company_id, "buyer")
            | self._company_side(company_id, "seller")
        )
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(TransactionModel.tick_number.desc(), TransactionModel.id.desc())
            .offset(offset).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def summary_for_company(
        self, company_id: int, role: str = "buyer", run_id: Optional[int] = None,
    ) -> dict:
        """How many transactions, how many units, how much money — computed by the database."""
        stmt = select(
            func.count(TransactionModel.id),
            func.coalesce(func.sum(TransactionModel.quantity), 0),
            func.coalesce(
                func.sum(TransactionModel.quantity * TransactionModel.unit_price), 0.0
            ),
        ).where(self._company_side(company_id, role))
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        count, units, amount = self.session.exec(stmt).one()
        return {"count": count or 0, "units": units or 0, "amount": round(float(amount or 0), 2)}

    def get_for_product(
        self, product_id: int, limit: int = 50, offset: int = 0, run_id: Optional[int] = None,
    ) -> list[Transaction]:
        stmt = select(TransactionModel).where(TransactionModel.product_id == product_id)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        rows = self.session.exec(
            stmt.order_by(TransactionModel.tick_number.desc(), TransactionModel.id.desc())
            .offset(offset).limit(limit)
        ).all()
        return [r.to_domain() for r in rows]

    def summary_for_product(self, product_id: int, run_id: Optional[int] = None) -> dict:
        """
        Volumes and money moved for one product, on each side of the market.

        Keyed "purchases"/"sales" rather than by the enum value: the pages read
        as two sides of a trade, not as two codes.
        """
        result: dict = {}
        for side, kind in (("purchases", TransactionType.B2B), ("sales", TransactionType.B2C)):
            stmt = select(
                func.count(TransactionModel.id),
                func.coalesce(func.sum(TransactionModel.quantity), 0),
                func.coalesce(
                    func.sum(TransactionModel.quantity * TransactionModel.unit_price), 0.0
                ),
                func.min(TransactionModel.unit_price),
                func.max(TransactionModel.unit_price),
            ).where(
                (TransactionModel.product_id == product_id)
                & (TransactionModel.type == kind)
            )
            if run_id is not None:
                stmt = stmt.where(TransactionModel.run_id == run_id)
            count, units, amount, price_min, price_max = self.session.exec(stmt).one()
            result[side] = {
                "count": count or 0,
                "units": units or 0,
                "amount": round(float(amount or 0), 2),
                "price_min": round(float(price_min), 2) if price_min is not None else None,
                "price_max": round(float(price_max), 2) if price_max is not None else None,
            }
        return result

    def companies_for_product(
        self, product_id: int, run_id: Optional[int] = None, limit: int = 20,
    ) -> dict:
        """
        Who bought this product, and who sold it — the question a product page
        exists to answer. Two groupings done by the database, biggest first.
        """
        def _ranking(company_column, kind: TransactionType) -> list[dict]:
            stmt = (
                select(
                    company_column,
                    func.count(TransactionModel.id),
                    func.coalesce(func.sum(TransactionModel.quantity), 0),
                    func.coalesce(
                        func.sum(TransactionModel.quantity * TransactionModel.unit_price), 0.0
                    ),
                )
                .where(
                    (TransactionModel.product_id == product_id)
                    & (TransactionModel.type == kind)
                )
                .group_by(company_column)
                .order_by(func.sum(TransactionModel.quantity).desc())
                .limit(limit)
            )
            if run_id is not None:
                stmt = stmt.where(TransactionModel.run_id == run_id)
            return [
                {
                    "company_id": row[0],
                    "count": row[1],
                    "units": row[2] or 0,
                    "amount": round(float(row[3] or 0), 2),
                }
                for row in self.session.exec(stmt).all()
            ]

        return {
            "buyers": _ranking(TransactionModel.buyer_id, TransactionType.B2B),
            "sellers": _ranking(TransactionModel.seller_id, TransactionType.B2C),
        }

    # ------------------------------------------------------------------
    # Séries pour les courbes
    #
    # Le regroupement en paquets de ticks est fait par la base, pas après :
    # une partie de 19 000 ticks renverrait 19 000 lignes qu'il faudrait
    # aussitôt jeter, pour une courbe large de 700 pixels.
    # ------------------------------------------------------------------

    def _bucket(self, first_tick: int, bucket_size: int):
        return cast((TransactionModel.tick_number - first_tick) / bucket_size, Integer)

    def tick_bounds_for_product(
        self, product_id: int, run_id: Optional[int] = None
    ) -> tuple[int | None, int | None]:
        stmt = select(
            func.min(TransactionModel.tick_number), func.max(TransactionModel.tick_number)
        ).where(TransactionModel.product_id == product_id)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return tuple(self.session.exec(stmt).one())

    def tick_bounds_for_company(
        self, company_id: int, run_id: Optional[int] = None
    ) -> tuple[int | None, int | None]:
        stmt = select(
            func.min(TransactionModel.tick_number), func.max(TransactionModel.tick_number)
        ).where(
            self._company_side(company_id, "buyer") | self._company_side(company_id, "seller")
        )
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return tuple(self.session.exec(stmt).one())

    def price_series_for_product(
        self, product_id: int, first_tick: int, bucket_size: int,
        run_id: Optional[int] = None,
    ) -> dict[str, dict[int, float]]:
        """Average price per group of ticks, on each side of the market."""
        result: dict[str, dict[int, float]] = {}
        bucket = self._bucket(first_tick, bucket_size)
        for side, kind in (("purchases", TransactionType.B2B), ("sales", TransactionType.B2C)):
            stmt = (
                select(bucket.label("bucket"), func.avg(TransactionModel.unit_price))
                .where(
                    (TransactionModel.product_id == product_id)
                    & (TransactionModel.type == kind)
                )
                .group_by(bucket)
            )
            if run_id is not None:
                stmt = stmt.where(TransactionModel.run_id == run_id)
            result[side] = {
                int(row[0]): round(float(row[1]), 2) for row in self.session.exec(stmt).all()
            }
        return result

    def trade_flow_for_company(
        self, company_id: int, first_tick: int, bucket_size: int,
        run_id: Optional[int] = None,
    ) -> dict[int, float]:
        """
        Money earned minus money spent, per group of ticks.

        Sales count positive, purchases negative, so the caller only has to add
        the charges and run a total.
        """
        flows: dict[int, float] = {}
        bucket = self._bucket(first_tick, bucket_size)
        for sign, role in ((1.0, "seller"), (-1.0, "buyer")):
            stmt = (
                select(
                    bucket.label("bucket"),
                    func.sum(TransactionModel.quantity * TransactionModel.unit_price),
                )
                .where(self._company_side(company_id, role))
                .group_by(bucket)
            )
            if run_id is not None:
                stmt = stmt.where(TransactionModel.run_id == run_id)
            for index, amount in self.session.exec(stmt).all():
                flows[int(index)] = round(
                    flows.get(int(index), 0.0) + sign * float(amount or 0.0), 2
                )
        return flows

    def delete_all(self) -> None:
        """Used on full DB wipe (not called in normal flow since Stop preserves history)."""
        rows = self.session.exec(select(TransactionModel)).all()
        for row in rows:
            self.session.delete(row)
        self.session.commit()
