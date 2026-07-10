from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.product_category import ProductCategory


class ProductCategoryModel(SQLModel, table=True):
    __tablename__ = "product_categories"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    is_active: bool = Field(default=True)

    def to_domain(self) -> ProductCategory:
        return ProductCategory(
            id=self.id,
            name=self.name,
            is_active=self.is_active,
        )

    @staticmethod
    def from_domain(entity: ProductCategory) -> "ProductCategoryModel":
        return ProductCategoryModel(
            id=entity.id if entity.id else None,
            name=entity.name,
            is_active=entity.is_active,
        )
