from sqlmodel import Session, select

from app.domain.entities.supplier import Supplier
from app.persistence.models.supplier import SupplierModel, SupplierStockModel


class SupplierRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _load_stock(self, supplier_id: int) -> dict[int, int]:
        rows = self.session.exec(
            select(SupplierStockModel).where(SupplierStockModel.supplier_id == supplier_id)
        ).all()
        return {r.product_id: r.quantity for r in rows}

    def get_all(self, active_only: bool = True) -> list[Supplier]:
        stmt = select(SupplierModel)
        if active_only:
            stmt = stmt.where(SupplierModel.is_active == True)  # noqa: E712
        rows = self.session.exec(stmt).all()
        return [r.to_domain(self._load_stock(r.id)) for r in rows]

    def get_by_id(self, supplier_id: int) -> Supplier | None:
        row = self.session.get(SupplierModel, supplier_id)
        if not row:
            return None
        return row.to_domain(self._load_stock(supplier_id))

    def get_by_category(self, category_id: int) -> list[Supplier]:
        rows = self.session.exec(
            select(SupplierModel)
            .where(SupplierModel.category_id == category_id)
            .where(SupplierModel.is_active == True)  # noqa: E712
        ).all()
        return [r.to_domain(self._load_stock(r.id)) for r in rows]

    def save(self, supplier: Supplier) -> Supplier:
        model = SupplierModel.from_domain(supplier)
        self.session.add(model)
        self.session.flush()  # get the generated id before saving stock

        for product_id, quantity in supplier.stock.items():
            stock_row = SupplierStockModel(
                supplier_id=model.id,
                product_id=product_id,
                quantity=quantity,
            )
            self.session.add(stock_row)

        self.session.commit()
        self.session.refresh(model)
        return model.to_domain(supplier.stock)

    def update_stock(self, supplier_id: int, product_id: int, quantity: int) -> None:
        """Update a single product stock entry for a supplier."""
        row = self.session.exec(
            select(SupplierStockModel)
            .where(SupplierStockModel.supplier_id == supplier_id)
            .where(SupplierStockModel.product_id == product_id)
        ).first()

        if row:
            row.quantity = quantity
            self.session.add(row)
        else:
            self.session.add(SupplierStockModel(
                supplier_id=supplier_id,
                product_id=product_id,
                quantity=quantity,
            ))
        self.session.commit()

    def update_budget_and_status(self, supplier: Supplier) -> None:
        """Persist status changes."""
        row = self.session.get(SupplierModel, supplier.id)
        if row:
            row.is_active = supplier.is_active
            self.session.add(row)
            self.session.commit()

    def name_map(self) -> dict[int, str]:
        """
        {id: name} for every supplier — used to resolve names on the exploration
        pages without loading each supplier's stock.
        """
        rows = self.session.exec(select(SupplierModel.id, SupplierModel.name)).all()
        return {row[0]: row[1] for row in rows}

    def count(self) -> int:
        return len(self.session.exec(select(SupplierModel)).all())
