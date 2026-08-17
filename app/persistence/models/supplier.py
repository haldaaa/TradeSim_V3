from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.supplier import Supplier


class SupplierModel(SQLModel, table=True):
    __tablename__ = "suppliers"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    category_id: int = Field(foreign_key="product_categories.id", index=True)
    stock_max: int = Field(default=500)
    production_per_tick: int = Field(default=5)
    is_active: bool = Field(default=True)
    is_seed: bool = Field(default=True)   # False for dynamically spawned suppliers

    def to_domain(self, stock: dict[int, int] | None = None) -> Supplier:
        return Supplier(
            id=self.id,
            name=self.name,
            category_id=self.category_id,
            stock=stock or {},
            stock_max=self.stock_max,
            is_active=self.is_active,
            production_per_tick=self.production_per_tick,
        )

    @staticmethod
    def from_domain(entity: Supplier) -> "SupplierModel":
        return SupplierModel(
            id=entity.id if entity.id else None,
            name=entity.name,
            category_id=entity.category_id,
            stock_max=entity.stock_max,
            is_active=entity.is_active,
            production_per_tick=entity.production_per_tick,
        )


class SupplierStockModel(SQLModel, table=True):
    """Stock per product per supplier — separate table to avoid JSON columns."""
    __tablename__ = "supplier_stocks"

    id: Optional[int] = Field(default=None, primary_key=True)
    supplier_id: int = Field(foreign_key="suppliers.id", index=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    quantity: int = Field(default=0)
