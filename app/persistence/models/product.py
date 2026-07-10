from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.product import Product


class ProductModel(SQLModel, table=True):
    __tablename__ = "products"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    base_price: float
    category_id: int = Field(foreign_key="product_categories.id", index=True)
    is_active: bool = Field(default=True)

    def to_domain(self) -> Product:
        return Product(
            id=self.id,
            name=self.name,
            base_price=self.base_price,
            category_id=self.category_id,
            is_active=self.is_active,
        )

    @staticmethod
    def from_domain(entity: Product) -> "ProductModel":
        return ProductModel(
            id=entity.id if entity.id else None,
            name=entity.name,
            base_price=entity.base_price,
            category_id=entity.category_id,
            is_active=entity.is_active,
        )
