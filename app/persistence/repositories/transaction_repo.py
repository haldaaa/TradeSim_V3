from typing import Optional

from sqlmodel import Session, select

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
        stmt = select(TransactionModel)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return len(self.session.exec(stmt).all())

    def count_by_type(self, transaction_type: TransactionType, run_id: Optional[int] = None) -> int:
        stmt = select(TransactionModel).where(TransactionModel.type == transaction_type)
        if run_id is not None:
            stmt = stmt.where(TransactionModel.run_id == run_id)
        return len(self.session.exec(stmt).all())

    def delete_all(self) -> None:
        """Used on full DB wipe (not called in normal flow since Stop preserves history)."""
        rows = self.session.exec(select(TransactionModel)).all()
        for row in rows:
            self.session.delete(row)
        self.session.commit()
