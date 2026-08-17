from sqlmodel import Session, select

from app.domain.entities.product import Product
from app.persistence.models.product import ProductModel


class ProductRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_all(self, active_only: bool = True) -> list[Product]:
        stmt = select(ProductModel)
        if active_only:
            stmt = stmt.where(ProductModel.is_active == True)  # noqa: E712
        return [r.to_domain() for r in self.session.exec(stmt).all()]

    def get_by_id(self, product_id: int) -> Product | None:
        row = self.session.get(ProductModel, product_id)
        return row.to_domain() if row else None

    def get_by_category(self, category_id: int, active_only: bool = True) -> list[Product]:
        stmt = select(ProductModel).where(ProductModel.category_id == category_id)
        if active_only:
            stmt = stmt.where(ProductModel.is_active == True)  # noqa: E712
        return [r.to_domain() for r in self.session.exec(stmt).all()]

    def save(self, product: Product) -> Product:
        model = ProductModel.from_domain(product)
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model.to_domain()

    def name_map(self) -> dict[int, str]:
        """{id: name} for every product — used to resolve names on the exploration pages."""
        rows = self.session.exec(select(ProductModel.id, ProductModel.name)).all()
        return {row[0]: row[1] for row in rows}

    def count(self) -> int:
        return len(self.session.exec(select(ProductModel)).all())
