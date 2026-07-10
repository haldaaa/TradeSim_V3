from sqlmodel import Session, select

from app.domain.entities.product_category import ProductCategory
from app.persistence.models.product_category import ProductCategoryModel


class ProductCategoryRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(self) -> list[ProductCategory]:
        rows = self.session.exec(select(ProductCategoryModel)).all()
        return [r.to_domain() for r in rows]

    def get_by_id(self, category_id: int) -> ProductCategory | None:
        row = self.session.get(ProductCategoryModel, category_id)
        return row.to_domain() if row else None

    def save(self, category: ProductCategory) -> ProductCategory:
        model = ProductCategoryModel.from_domain(category)
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model.to_domain()
