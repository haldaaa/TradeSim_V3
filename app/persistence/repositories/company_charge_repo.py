from typing import Optional

from sqlalchemy import Integer, cast
from sqlmodel import Session, func, select

from app.persistence.models.company_charge import CompanyChargeModel


class CompanyChargeRepository:
    """Read and write the per-company charge ledger."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def add_many(
        self,
        charges: list[dict],
        tick_number: int,
        charge_type: str = "operating_costs",
        run_id: Optional[int] = None,
    ) -> int:
        """
        Record one levy for several companies at once.

        Each entry carries company_id, company_name, amount, base_amount and
        tax_rate, so a row remains self-explanatory long after the settings have
        changed. Written in a single flush + commit rather than one per company —
        a levy touches every active company, so the batch matters as the market grows.
        """
        if not charges:
            return 0

        self.session.add_all([
            CompanyChargeModel(
                company_id=entry["company_id"],
                company_name=entry["company_name"],
                charge_type=charge_type,
                amount=entry["amount"],
                base_amount=entry.get("base_amount", entry["amount"]),
                tax_rate=entry.get("tax_rate", 1.0),
                tick_number=tick_number,
                run_id=run_id,
            )
            for entry in charges
        ])
        self.session.commit()
        return len(charges)

    def totals_by_company(self, run_id: Optional[int] = None) -> list[dict]:
        """
        How much each company paid, cumulated. Sorted by amount, biggest first.
        Includes companies that have since gone bankrupt or been deleted.
        """
        stmt = (
            select(
                CompanyChargeModel.company_id,
                CompanyChargeModel.company_name,
                func.sum(CompanyChargeModel.amount).label("total_paid"),
                func.count(CompanyChargeModel.id).label("charges_count"),
                func.min(CompanyChargeModel.tick_number).label("first_tick"),
                func.max(CompanyChargeModel.tick_number).label("last_tick"),
            )
            .group_by(CompanyChargeModel.company_id, CompanyChargeModel.company_name)
            .order_by(func.sum(CompanyChargeModel.amount).desc())
        )
        if run_id is not None:
            stmt = stmt.where(CompanyChargeModel.run_id == run_id)

        return [
            {
                "company_id": row[0],
                "company_name": row[1],
                "total_paid": round(float(row[2]), 2),
                "charges_count": row[3],
                "first_tick": row[4],
                "last_tick": row[5],
            }
            for row in self.session.exec(stmt).all()
        ]

    def get_for_company(
        self,
        company_id: int,
        run_id: Optional[int] = None,
        limit: int = 100,
    ) -> list[CompanyChargeModel]:
        """Detail of every charge paid by one company, most recent first."""
        stmt = select(CompanyChargeModel).where(CompanyChargeModel.company_id == company_id)
        if run_id is not None:
            stmt = stmt.where(CompanyChargeModel.run_id == run_id)
        stmt = stmt.order_by(CompanyChargeModel.tick_number.desc()).limit(limit)
        return list(self.session.exec(stmt).all())

    def get_by_tick(self, tick_number: int, run_id: Optional[int] = None) -> list[CompanyChargeModel]:
        """Charges levied on this precise tick, biggest payer first."""
        stmt = select(CompanyChargeModel).where(CompanyChargeModel.tick_number == tick_number)
        if run_id is not None:
            stmt = stmt.where(CompanyChargeModel.run_id == run_id)
        return list(self.session.exec(stmt.order_by(CompanyChargeModel.amount.desc())).all())

    def summary_for_company(self, company_id: int, run_id: Optional[int] = None) -> dict:
        """
        How many levies a company paid, and how much in total.

        The count comes from the database rather than from the length of a
        displayed list, which is capped and would understate a long game.
        """
        stmt = select(
            func.count(CompanyChargeModel.id),
            func.coalesce(func.sum(CompanyChargeModel.amount), 0.0),
        ).where(CompanyChargeModel.company_id == company_id)
        if run_id is not None:
            stmt = stmt.where(CompanyChargeModel.run_id == run_id)
        count, total = self.session.exec(stmt).one()
        return {"count": count or 0, "total": round(float(total or 0.0), 2)}

    def total_for_company(self, company_id: int, run_id: Optional[int] = None) -> float:
        return self.summary_for_company(company_id, run_id=run_id)["total"]

    def charges_by_bucket(
        self, company_id: int, first_tick: int, bucket_size: int,
        run_id: Optional[int] = None,
    ) -> dict[int, float]:
        """
        What a company paid, per group of ticks — same slicing as its trade
        flows, so the two can be added to draw a single result curve.
        """
        bucket = cast(
            (CompanyChargeModel.tick_number - first_tick) / bucket_size, Integer
        )
        stmt = (
            select(bucket.label("bucket"), func.sum(CompanyChargeModel.amount))
            .where(CompanyChargeModel.company_id == company_id)
            .group_by(bucket)
        )
        if run_id is not None:
            stmt = stmt.where(CompanyChargeModel.run_id == run_id)
        return {
            int(index): round(float(amount or 0.0), 2)
            for index, amount in self.session.exec(stmt).all()
        }
