"""
Simulation actions — one function per step of the tick cycle.

Each function:
- Receives domain objects + a DB session
- Applies business rules (via domain/rules.py)
- Persists the result (via repositories)
- Returns a summary for the engine to log

No randomization logic here — that lives in randomizer.py.
No business rules here — those live in domain/rules.py.
"""

import random
from typing import Optional

from sqlmodel import Session

from app.config.settings import settings
from app.domain.entities.company import Company
from app.domain.entities.product import Product
from app.domain.entities.supplier import Supplier
from app.domain.entities.transaction import Transaction
from app.domain.enums import TransactionType
from app.domain.rules import (
    can_company_buy,
    can_customer_buy_from,
    clamp_tax_rate,
    get_effective_price,
    get_effective_production,
    is_category_blocked,
    is_product_blocked,
)
from app.persistence.models.company import CompanyModel, CompanyInventoryModel
from app.persistence.models.supplier import SupplierStockModel
from app.persistence.models.transaction import TransactionModel
from app.persistence.repositories.company_repo import CompanyRepository
from app.persistence.repositories.product_repo import ProductRepository
from app.persistence.repositories.supplier_repo import SupplierRepository
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.observability.metrics import metrics
from app.simulation import randomizer
from app.utils import utcnow


def _blocked_reason(message: str) -> str:
    """Map a human-readable rejection message from rules.py to a metric label."""
    if "afford" in message:
        return "budget"
    if "insufficient stock" in message:
        return "stock"
    if "inventory full" in message:
        return "inventory"
    return "other"


# ---------------------------------------------------------------------------
# Step 1 — Restock suppliers
# ---------------------------------------------------------------------------

def restock_suppliers(session: Session, active_events: Optional[list] = None) -> int:
    """
    Every tick: each active supplier produces a limited number of units of each
    product in its category.

    Production is an absolute quantity, not a share of the maximum stock. The
    difference is the whole point: a share always refills a supplier no matter
    how much was bought from it, so a shortage could never last. With a fixed
    output, demand above capacity empties the shelves and stays empty.

    Returns number of suppliers that produced something.
    """
    supplier_repo = SupplierRepository(session)
    product_repo = ProductRepository(session)

    suppliers = supplier_repo.get_all(active_only=True)
    active_events = active_events or []
    count = 0

    for supplier in suppliers:
        products = product_repo.get_by_category(supplier.category_id)
        produced_any = False
        for product in products:
            output = get_effective_production(supplier, active_events)
            current = supplier.get_stock(product.id)
            new_qty = min(current + output, supplier.stock_max)
            if new_qty != current:
                supplier_repo.update_stock(supplier.id, product.id, new_qty)
                produced_any = True
        if produced_any:
            count += 1

    return count


# ---------------------------------------------------------------------------
# Step 2 — Company purchases (B2B)
# ---------------------------------------------------------------------------

def process_company_purchases(
    session: Session,
    tick_number: int,
    active_events: list,
    run_id: Optional[int] = None,
) -> int:
    """
    For each active company: roll dice, then attempt to buy 1-N products
    from available suppliers.
    Returns total number of B2B transactions created.
    """
    company_repo = CompanyRepository(session)
    supplier_repo = SupplierRepository(session)
    product_repo = ProductRepository(session)
    transaction_repo = TransactionRepository(session)

    companies = company_repo.get_all(active_only=True)
    total_transactions = 0

    for company in companies:
        if not randomizer.should_company_buy():
            continue

        nb_products = randomizer.how_many_products_to_buy()
        available_products = product_repo.get_all(active_only=True)

        # Filter out blocked products
        available_products = [
            p for p in available_products
            if not is_product_blocked(p, active_events)
            and not is_category_blocked(p.category_id, active_events)
        ]

        if not available_products:
            continue

        # Pick up to nb_products distinct products randomly
        chosen_products = random.sample(
            available_products,
            min(nb_products, len(available_products)),
        )

        for product in chosen_products:
            quantity = randomizer.how_many_units_to_buy()
            unit_price = get_effective_price(product, active_events)

            # Find a supplier in the right category with enough stock
            suppliers = supplier_repo.get_by_category(product.category_id)
            eligible = [s for s in suppliers if s.has_stock(product.id, quantity)]

            if not eligible:
                continue

            supplier = random.choice(eligible)

            ok, reason = can_company_buy(company, supplier, product, quantity, unit_price)
            if not ok:
                metrics.record_purchase_blocked(_blocked_reason(reason))
                continue

            # Execute transaction
            cost = unit_price * quantity
            company.budget -= cost
            company.add_to_inventory(product.id, quantity)

            # Persist
            company_repo.update_budget_and_status(company)
            company_repo.update_inventory(company.id, product.id, company.get_inventory(product.id))
            supplier_repo.update_stock(supplier.id, product.id, supplier.get_stock(product.id) - quantity)

            transaction_repo.save(Transaction(
                id=0,
                type=TransactionType.B2B,
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
                seller_id=supplier.id,
                buyer_id=company.id,
                tick_number=tick_number,
                created_at=utcnow(),
            ), run_id=run_id)
            total_transactions += 1
            metrics.record_b2b_purchase(cost, quantity)

            from app.logging.business_log import log_event
            log_event(
                session, tick_number, "info",
                f"{company.name} achète {quantity}x {product.name} "
                f"à {supplier.name} ({round(unit_price * quantity, 2)}€)",
                run_id=run_id,
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
            )

    return total_transactions


# ---------------------------------------------------------------------------
# Step 3 — Customer market consumption (B2C)
# ---------------------------------------------------------------------------

def process_customer_consumption(
    session: Session,
    tick_number: int,
    active_events: list,
    run_id: Optional[int] = None,
) -> int:
    """
    The customer market consumes a random % of all company inventories.
    Consumption is distributed proportionally across companies per product.
    Returns total number of B2C transactions created.
    """
    company_repo = CompanyRepository(session)
    product_repo = ProductRepository(session)
    transaction_repo = TransactionRepository(session)

    companies = company_repo.get_all(active_only=True)
    products = product_repo.get_all(active_only=True)
    rate = randomizer.customer_consumption_rate()
    total_transactions = 0

    for product in products:
        # Gather total inventory of this product across all companies
        companies_with_stock = [
            (c, c.get_inventory(product.id))
            for c in companies
            if c.get_inventory(product.id) > 0
        ]

        if not companies_with_stock:
            continue

        total_available = sum(qty for _, qty in companies_with_stock)
        to_consume = int(total_available * rate)

        if to_consume == 0:
            continue

        # Distribute proportionally
        for company, company_stock in companies_with_stock:
            share = int(to_consume * (company_stock / total_available))
            if share == 0:
                continue

            ok, _ = can_customer_buy_from(company, product.id, share)
            if not ok:
                continue

            selling_price = company.selling_price(get_effective_price(product, active_events))
            revenue = selling_price * share

            company.deduct_from_inventory(product.id, share)
            company.budget += revenue

            company_repo.update_budget_and_status(company)
            company_repo.update_inventory(company.id, product.id, company.get_inventory(product.id))

            transaction_repo.save(Transaction(
                id=0,
                type=TransactionType.B2C,
                product_id=product.id,
                quantity=share,
                unit_price=selling_price,
                seller_id=company.id,
                buyer_id=0,  # 0 = customer market
                tick_number=tick_number,
                created_at=utcnow(),
            ), run_id=run_id)
            total_transactions += 1
            metrics.record_b2c_sale(revenue, share)

            from app.logging.setup import get_business_logger
            get_business_logger().info(
                "tradesim.transaction.b2c",
                tick=tick_number,
                run_id=run_id,
                product_id=product.id,
                quantity=share,
                unit_price=selling_price,
                total=round(selling_price * share, 2),
                seller_id=company.id,
            )

    return total_transactions


# ---------------------------------------------------------------------------
# Company taxation — shared by optional rules and (future) fiscal events
# ---------------------------------------------------------------------------

def apply_tax_rate_change(
    session: Session,
    company: Company,
    new_rate: float,
    reason: str,
    tick_number: int,
    run_id: Optional[int] = None,
) -> float:
    """
    Change one company's tax rate, and say why.

    Single entry point for anything that touches a tax rate — today the reset at
    Stop, tomorrow fiscal events. `reason` is mandatory on purpose: a rate that
    moves without an explanation is untraceable, and the whole point of this
    field is to be able to reconstruct afterwards what happened and why.

    Bounds are a business invariant and live in the domain layer
    (`domain.rules.clamp_tax_rate`), not here.
    """
    from app.logging.business_log import log_event
    from app.persistence.repositories.company_repo import CompanyRepository

    clamped = clamp_tax_rate(new_rate)
    previous = company.tax_rate
    if clamped == previous:
        return previous

    company.tax_rate = clamped
    CompanyRepository(session).update_tax_rate(company.id, clamped)

    direction = "majoré" if clamped > previous else "allégé"
    log_event(
        session, tick_number, "warning",
        f"🧾 Taux d'imposition {direction} : {company.name} "
        f"×{previous:.2f} → ×{clamped:.2f} ({reason})",
        run_id=run_id,
        company_id=company.id,
        company_name=company.name,
        tax_rate_before=previous,
        tax_rate_after=clamped,
        reason=reason,
    )
    return clamped


# ---------------------------------------------------------------------------
# Step 6 — Bankruptcy check (end of tick, safety net)
# ---------------------------------------------------------------------------

def check_bankruptcies(
    session: Session,
    tick_number: int,
    run_id: Optional[int] = None,
) -> int:
    """
    Safety net: deactivate all active companies whose budget is below the
    bankruptcy threshold. This catches companies that skipped buying in
    step 2 (and were therefore never checked inline).
    Returns number of companies deactivated.
    """
    from app.logging.business_log import log_event

    company_repo = CompanyRepository(session)
    companies = company_repo.get_all(active_only=True)
    deactivated = 0

    for company in companies:
        if company.budget < settings.company_bankruptcy_threshold:
            company.is_active = False
            company_repo.update_budget_and_status(company)
            metrics.record_bankruptcy()
            log_event(
                session, tick_number, "warning",
                f"⚠ {company.name} en faillite (budget restant : {round(company.budget, 2)}€)",
                run_id=run_id,
                company_id=company.id,
            )
            deactivated += 1

    return deactivated


# ---------------------------------------------------------------------------
# Step 7 — Dynamic entity creation
# ---------------------------------------------------------------------------

def spawn_entities(
    session: Session,
    tick_number: int,
    run_id: Optional[int] = None,
) -> None:
    """
    Probabilistically spawn new companies and suppliers if within caps.
    New entities are flagged is_seed=False so they are cleaned up on Stop.
    Controlled by dynamic_entity_creation_enabled in settings.
    """
    if not settings.dynamic_entity_creation_enabled:
        return

    from app.logging.business_log import log_event
    from app.persistence.models.supplier import SupplierModel, SupplierStockModel
    from app.persistence.repositories.product_category_repo import ProductCategoryRepository
    from app.simulation.name_generator import generate_company_name, generate_supplier_name

    company_repo = CompanyRepository(session)
    supplier_repo = SupplierRepository(session)
    product_repo = ProductRepository(session)

    # --- Spawn company ---
    if (
        randomizer.should_spawn_company()
        and len(company_repo.get_all(active_only=True)) < settings.max_companies
    ):
        new_company = CompanyModel(
            name=generate_company_name(),
            budget=randomizer.new_company_budget(),
            margin_rate=randomizer.new_company_margin(),
            inventory_max=settings.company_inventory_max,
            is_active=True,
            is_seed=False,   # Dynamic — will be deleted on Stop
        )
        session.add(new_company)
        session.commit()
        metrics.record_company_spawned()
        log_event(
            session, tick_number, "info",
            f"🏢 Nouvelle entreprise créée : {new_company.name} "
            f"(budget : {new_company.budget:.0f}€)",
            run_id=run_id,
            company_id=new_company.id,
        )

    # --- Spawn supplier ---
    if (
        randomizer.should_spawn_supplier()
        and len(supplier_repo.get_all(active_only=True)) < settings.max_suppliers
    ):
        categories = ProductCategoryRepository(session).get_all()
        active_cats = [c for c in categories if c.is_active]
        if active_cats:
            category = random.choice(active_cats)
            products = product_repo.get_by_category(category.id)

            new_supplier = SupplierModel(
                name=generate_supplier_name(),
                category_id=category.id,
                stock_max=settings.supplier_stock_max,
                production_per_tick=settings.supplier_production_per_tick,
                is_active=True,
                is_seed=False,   # Dynamic — will be deleted on Stop
            )
            session.add(new_supplier)
            session.flush()

            for product in products:
                session.add(SupplierStockModel(
                    supplier_id=new_supplier.id,
                    product_id=product.id,
                    quantity=randomizer.new_supplier_stock(),
                ))
            session.commit()
            metrics.record_supplier_spawned()

            log_event(
                session, tick_number, "info",
                f"🏭 Nouveau fournisseur créé : {new_supplier.name} "
                f"(catégorie : {category.name})",
                run_id=run_id,
                supplier_id=new_supplier.id,
            )
