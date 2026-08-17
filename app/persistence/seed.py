"""
Seed data — populates the DB with the initial state of the simulation.

Seeded only if the DB is empty (controlled by settings.seed_on_startup_if_empty).
Called from app/main.py on startup.

Initial data:
  - 3 product categories
  - 4 products per category (12 total) with individual base prices
  - 5 suppliers specialized by category, with random stock per product
  - 8 companies with random budgets and margin rates
"""

import random

from sqlmodel import Session, delete, select

from app.config.settings import settings
from app.domain.rules import DEFAULT_TAX_RATE
from app.persistence.models.company import CompanyInventoryModel, CompanyModel
from app.persistence.models.product import ProductModel
from app.persistence.models.product_category import ProductCategoryModel
from app.persistence.models.supplier import SupplierModel, SupplierStockModel
from app.simulation.name_generator import generate_company_name, generate_supplier_name

# ---------------------------------------------------------------------------
# Catalogue (source of truth for seed)
# ---------------------------------------------------------------------------

CATALOGUE: list[dict] = [
    # Alimentation (category index 0)
    {"name": "Café",    "base_price": 8.0,   "category": "Alimentation"},
    {"name": "Farine",  "base_price": 2.0,   "category": "Alimentation"},
    {"name": "Huile",   "base_price": 5.0,   "category": "Alimentation"},
    {"name": "Sucre",   "base_price": 3.0,   "category": "Alimentation"},
    # Électronique (category index 1)
    {"name": "Smartphone",       "base_price": 400.0, "category": "Électronique"},
    {"name": "Casque audio",     "base_price": 80.0,  "category": "Électronique"},
    {"name": "Câble USB",        "base_price": 10.0,  "category": "Électronique"},
    {"name": "Batterie externe", "base_price": 35.0,  "category": "Électronique"},
    # Vêtements (category index 2)
    {"name": "T-shirt",    "base_price": 20.0,  "category": "Vêtements"},
    {"name": "Jean",       "base_price": 60.0,  "category": "Vêtements"},
    {"name": "Veste",      "base_price": 120.0, "category": "Vêtements"},
    {"name": "Chaussettes","base_price": 8.0,   "category": "Vêtements"},
]

# 5 suppliers distributed across 3 categories (2 / 2 / 1)
SUPPLIER_CATEGORIES = [
    "Alimentation",
    "Alimentation",
    "Électronique",
    "Électronique",
    "Vêtements",
]


# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------

def seed_categories(session: Session) -> dict[str, int]:
    """Insert the 3 product categories. Returns {name: id}."""
    names = ["Alimentation", "Électronique", "Vêtements"]
    id_map: dict[str, int] = {}
    for name in names:
        model = ProductCategoryModel(name=name, is_active=True)
        session.add(model)
        session.flush()
        id_map[name] = model.id
    return id_map


def seed_products(session: Session, category_id_map: dict[str, int]) -> dict[str, int]:
    """Insert the 12 products. Returns {name: id}."""
    id_map: dict[str, int] = {}
    for item in CATALOGUE:
        model = ProductModel(
            name=item["name"],
            base_price=item["base_price"],
            category_id=category_id_map[item["category"]],
            is_active=True,
        )
        session.add(model)
        session.flush()
        id_map[item["name"]] = model.id
    return id_map


def seed_suppliers(
    session: Session,
    category_id_map: dict[str, int],
    product_id_map: dict[str, int],
) -> None:
    """Insert 5 suppliers with random stock per product in their category."""
    products_by_category: dict[str, list[int]] = {}
    for item in CATALOGUE:
        cat = item["category"]
        products_by_category.setdefault(cat, [])
        products_by_category[cat].append(product_id_map[item["name"]])

    for category_name in SUPPLIER_CATEGORIES:
        supplier = SupplierModel(
            name=generate_supplier_name(),
            category_id=category_id_map[category_name],
            stock_max=settings.supplier_stock_max,
            production_per_tick=settings.supplier_production_per_tick,
            is_active=True,
            is_seed=True,
        )
        session.add(supplier)
        session.flush()

        for product_id in products_by_category[category_name]:
            quantity = random.randint(
                settings.supplier_initial_stock_min,
                settings.supplier_initial_stock_max,
            )
            session.add(SupplierStockModel(
                supplier_id=supplier.id,
                product_id=product_id,
                quantity=quantity,
            ))


def seed_companies(session: Session) -> None:
    """Insert 8 companies with random budgets and margin rates."""
    for _ in range(settings.initial_company_count):
        budget = round(random.uniform(
            settings.company_initial_budget_min,
            settings.company_initial_budget_max,
        ), 2)
        margin_rate = round(random.uniform(
            settings.company_margin_min,
            settings.company_margin_max,
        ), 4)
        company = CompanyModel(
            name=generate_company_name(),
            budget=budget,
            margin_rate=margin_rate,
            inventory_max=settings.company_inventory_max,
            is_active=True,
            is_seed=True,
        )
        session.add(company)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run_seed(session: Session) -> bool:
    """
    Run the full seed if the DB is empty.
    Returns True if seed was applied, False if skipped.
    """
    existing = session.exec(select(ProductCategoryModel)).first()

    if existing is not None:
        return False  # Already seeded

    category_id_map = seed_categories(session)
    product_id_map = seed_products(session, category_id_map)
    seed_suppliers(session, category_id_map, product_id_map)
    seed_companies(session)
    session.commit()
    return True


# ---------------------------------------------------------------------------
# Reset — called by stop_runner() to restore exact seed state
# ---------------------------------------------------------------------------

def reset_entities(session: Session) -> None:
    """
    Restore the simulation to its exact seed state:

    - Dynamic companies (is_seed=False) and their inventories are DELETED
    - Dynamic suppliers (is_seed=False) and their stocks are DELETED
    - Seed companies: budget reset to a fresh random value, re-activated, inventory cleared
    - Seed suppliers: stock reset to a fresh random value, re-activated

    This ensures that after a Stop, the next Start always begins with exactly
    the 8 seed companies and 5 seed suppliers, as if starting fresh.
    """
    # --- Delete dynamic companies (children first: inventories, then companies) ---
    dynamic_company_ids = session.exec(
        select(CompanyModel.id).where(CompanyModel.is_seed == False)  # noqa: E712
    ).all()
    if dynamic_company_ids:
        session.exec(
            delete(CompanyInventoryModel)
            .where(CompanyInventoryModel.company_id.in_(dynamic_company_ids))
        )
        session.exec(
            delete(CompanyModel).where(CompanyModel.id.in_(dynamic_company_ids))
        )

    # --- Delete dynamic suppliers (children first: stocks, then suppliers) ---
    dynamic_supplier_ids = session.exec(
        select(SupplierModel.id).where(SupplierModel.is_seed == False)  # noqa: E712
    ).all()
    if dynamic_supplier_ids:
        session.exec(
            delete(SupplierStockModel)
            .where(SupplierStockModel.supplier_id.in_(dynamic_supplier_ids))
        )
        session.exec(
            delete(SupplierModel).where(SupplierModel.id.in_(dynamic_supplier_ids))
        )

    session.flush()

    # --- Reset seed companies ---
    seed_companies = session.exec(
        select(CompanyModel).where(CompanyModel.is_seed == True)  # noqa: E712
    ).all()
    # Tax rates are reset too: a new run starts from a neutral fiscal state,
    # exactly as budgets and inventories do. Companies that ended the run with a
    # rate moved by an event are reported, so the reset itself is traceable.
    # The values are COPIED before the loop runs — keeping references would log
    # the rates after they have already been set back to 1.0.
    previous_rates = {
        c.name: c.tax_rate for c in seed_companies if c.tax_rate != DEFAULT_TAX_RATE
    }

    for company in seed_companies:
        company.budget = round(random.uniform(
            settings.company_initial_budget_min,
            settings.company_initial_budget_max,
        ), 2)
        company.is_active = True
        company.tax_rate = DEFAULT_TAX_RATE
        session.add(company)

    if previous_rates:
        from app.logging.setup import get_tech_logger
        get_tech_logger().info(
            "tradesim.reset.tax_rates",
            companies_reset=len(previous_rates),
            previous_rates=previous_rates,
        )

    # Clear all remaining inventories (seed companies start with empty stock)
    all_inventories = session.exec(select(CompanyInventoryModel)).all()
    for inv in all_inventories:
        session.delete(inv)

    # --- Reset seed suppliers ---
    seed_suppliers = session.exec(
        select(SupplierModel).where(SupplierModel.is_seed == True)  # noqa: E712
    ).all()
    for supplier in seed_suppliers:
        supplier.is_active = True
        # Production returns to the configured value: a new game starts from a
        # neutral industrial state, exactly as budgets and tax rates do. A future
        # event that damaged a factory must not leak into the next game.
        supplier.production_per_tick = settings.supplier_production_per_tick
        session.add(supplier)
        stock_rows = session.exec(
            select(SupplierStockModel)
            .where(SupplierStockModel.supplier_id == supplier.id)
        ).all()
        for stock_row in stock_rows:
            stock_row.quantity = random.randint(
                settings.supplier_initial_stock_min,
                settings.supplier_initial_stock_max,
            )
            session.add(stock_row)

    session.commit()
