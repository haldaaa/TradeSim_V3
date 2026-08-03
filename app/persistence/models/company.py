from typing import Optional

from sqlmodel import Field, SQLModel

from app.domain.entities.company import Company


class CompanyModel(SQLModel, table=True):
    __tablename__ = "companies"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    budget: float
    margin_rate: float
    inventory_max: int = Field(default=300)
    is_active: bool = Field(default=True)
    is_seed: bool = Field(default=True)   # False for dynamically spawned companies
    tax_rate: float = Field(default=1.0)  # Multiplier on the operating cost (1.0 = standard)

    def to_domain(self, inventory: dict[int, int] | None = None) -> Company:
        return Company(
            id=self.id,
            name=self.name,
            budget=self.budget,
            margin_rate=self.margin_rate,
            inventory=inventory or {},
            inventory_max=self.inventory_max,
            is_active=self.is_active,
            tax_rate=self.tax_rate,
        )

    @staticmethod
    def from_domain(entity: Company) -> "CompanyModel":
        return CompanyModel(
            id=entity.id if entity.id else None,
            name=entity.name,
            budget=entity.budget,
            margin_rate=entity.margin_rate,
            inventory_max=entity.inventory_max,
            is_active=entity.is_active,
            tax_rate=entity.tax_rate,
        )


class CompanyInventoryModel(SQLModel, table=True):
    """Inventory per product per company — separate table."""
    __tablename__ = "company_inventories"

    id: Optional[int] = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    product_id: int = Field(foreign_key="products.id", index=True)
    quantity: int = Field(default=0)
