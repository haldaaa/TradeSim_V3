from sqlmodel import Session, select

from app.domain.entities.company import Company
from app.persistence.models.company import CompanyInventoryModel, CompanyModel


class CompanyRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _load_inventory(self, company_id: int) -> dict[int, int]:
        rows = self.session.exec(
            select(CompanyInventoryModel).where(CompanyInventoryModel.company_id == company_id)
        ).all()
        return {r.product_id: r.quantity for r in rows}

    def get_all(self, active_only: bool = True) -> list[Company]:
        stmt = select(CompanyModel)
        if active_only:
            stmt = stmt.where(CompanyModel.is_active == True)  # noqa: E712
        rows = self.session.exec(stmt).all()
        return [r.to_domain(self._load_inventory(r.id)) for r in rows]

    def get_by_id(self, company_id: int) -> Company | None:
        row = self.session.get(CompanyModel, company_id)
        if not row:
            return None
        return row.to_domain(self._load_inventory(company_id))

    def save(self, company: Company) -> Company:
        model = CompanyModel.from_domain(company)
        self.session.add(model)
        self.session.flush()

        for product_id, quantity in company.inventory.items():
            self.session.add(CompanyInventoryModel(
                company_id=model.id,
                product_id=product_id,
                quantity=quantity,
            ))

        self.session.commit()
        self.session.refresh(model)
        return model.to_domain(company.inventory)

    def update_budget_and_status(self, company: Company) -> None:
        """Persist budget and active status after each tick."""
        row = self.session.get(CompanyModel, company.id)
        if row:
            row.budget = company.budget
            row.is_active = company.is_active
            self.session.add(row)
            self.session.commit()

    def update_tax_rate(self, company_id: int, tax_rate: float) -> None:
        """Persist a company's tax rate. Callers go through apply_tax_rate_change()."""
        row = self.session.get(CompanyModel, company_id)
        if row:
            row.tax_rate = tax_rate
            self.session.add(row)
            self.session.commit()

    def update_inventory(self, company_id: int, product_id: int, quantity: int) -> None:
        """Update a single inventory entry for a company."""
        row = self.session.exec(
            select(CompanyInventoryModel)
            .where(CompanyInventoryModel.company_id == company_id)
            .where(CompanyInventoryModel.product_id == product_id)
        ).first()

        if row:
            row.quantity = quantity
            self.session.add(row)
        else:
            self.session.add(CompanyInventoryModel(
                company_id=company_id,
                product_id=product_id,
                quantity=quantity,
            ))
        self.session.commit()

    def name_map(self) -> dict[int, str]:
        """
        {id: name} for every company, active or not.

        Deliberately does NOT go through get_all(): that one loads each
        company's inventory, which costs one query per company. Here only two
        columns are read — the exploration pages resolve dozens of names per page.
        """
        rows = self.session.exec(select(CompanyModel.id, CompanyModel.name)).all()
        return {row[0]: row[1] for row in rows}

    def count(self) -> int:
        return len(self.session.exec(select(CompanyModel)).all())
