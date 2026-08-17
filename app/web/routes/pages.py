from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from app.config.settings import settings
from app.config.settings_catalog import CATALOG
from app.domain.enums import TransactionType
from app.domain.optional_rules import CATEGORY_LABELS, RULE_REGISTRY, is_rule_enabled
from app.events.definitions import EVENT_REGISTRY
from app.persistence.database import get_session
from app.persistence.repositories.company_charge_repo import CompanyChargeRepository
from app.persistence.repositories.company_repo import CompanyRepository
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.product_category_repo import ProductCategoryRepository
from app.persistence.repositories.product_repo import ProductRepository
from app.persistence.repositories.simulation_log_repo import SimulationLogRepository
from app.persistence.repositories.simulation_run_repo import SimulationRunRepository
from app.persistence.repositories.supplier_repo import SupplierRepository
from app.persistence.repositories.tick_repo import TickRepository
from app.persistence.repositories.transaction_repo import TransactionRepository
from app.simulation.state import simulation_state
from app.version import APP_VERSION
from app.web import presenters

templates = Jinja2Templates(directory="app/web/templates")
# Available in every template — used to version the stylesheet URL so a style
# change is never masked by a copy cached in the visitor's browser.
templates.env.globals["app_version"] = APP_VERSION


templates.env.filters["money"] = presenters.money
templates.env.filters["qty"] = presenters.quantity

router = APIRouter(tags=["pages"])


@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


def _rules_for_ui() -> list[dict]:
    """
    Everything the templates need about the optional rules, straight from the
    registry. Input kind is inferred from the current value, so adding a rule
    never requires touching a template.
    """
    return [
        {
            "rule": rule,
            "enabled": is_rule_enabled(rule.id),
            "category_label": CATEGORY_LABELS.get(rule.category, rule.category),
            "settings": [
                {
                    "name": name,
                    "value": getattr(settings, name, "—"),
                    "role": role,
                    "kind": "checkbox" if isinstance(getattr(settings, name, None), bool)
                            else "number",
                }
                for name, role in rule.parameters.items()
            ],
        }
        for rule in RULE_REGISTRY.values()
    ]


def _catalog_for_ui() -> list[dict]:
    """
    Turn the settings catalogue into what the form needs: label, unit,
    explanation, and an example computed from the values in force right now.
    """
    groups = []
    for group in CATALOG:
        docs = []
        for doc in group.docs:
            try:
                example = doc.example(settings) if doc.example else ""
            except Exception:  # noqa: BLE001 — a broken example must not break the page
                example = ""
            docs.append({
                "label": doc.label,
                "unit": doc.unit,
                "description": doc.description,
                "example": example,
                "fields": [
                    {
                        "name": f.name,
                        "value": getattr(settings, f.name, ""),
                        "min": f.min,
                        "max": f.max,
                        "step": f.step,
                        "kind": "checkbox"
                                if isinstance(getattr(settings, f.name, None), bool)
                                else "number",
                    }
                    for f in doc.fields
                ],
            })
        groups.append({"title": group.title, "note": group.note, "docs": docs})
    return groups


@router.get("/config", response_class=HTMLResponse)
def config_page(request: Request):
    """
    The whole form is generated: core settings from the catalogue, optional
    rules from their registry. Adding a setting or a rule adds no HTML here.
    """
    return templates.TemplateResponse(
        "config.html",
        {
            "request": request,
            "groups": _catalog_for_ui(),
            "optional_rules": _rules_for_ui(),
        },
    )


@router.get("/rules", response_class=HTMLResponse)
def rules_page(request: Request):
    """The optional-rules section is generated from the registry — single source of truth."""
    return templates.TemplateResponse(
        "rules.html",
        {"request": request, "optional_rules": _rules_for_ui()},
    )


# ---------------------------------------------------------------------------
# Exploration — read-only pages over the data already in the database
# ---------------------------------------------------------------------------

def _explored_run_id(session: Session) -> int | None:
    """
    Which run the exploration pages look at.

    The run in progress, and failing that the most recent one in the database —
    so the pages keep working after the application restarts, when the in-memory
    state is empty but the history is still there.

    This must NEVER return None while runs exist: without a run filter the
    queries would merge ticks bearing the same number across different runs, and
    silently show a mixture of two games.
    """
    if simulation_state.current_run_id is not None:
        return simulation_state.current_run_id
    latest = SimulationRunRepository(session).get_latest()
    return latest.id if latest else None


# Which event types aim at a product and which aim at a category — derived from
# the event registry, so adding a type in V2 changes nothing here.
PRODUCT_EVENT_TYPES = [t for t, d in EVENT_REGISTRY.items() if d.targets == "product"]
CATEGORY_EVENT_TYPES = [t for t, d in EVENT_REGISTRY.items() if d.targets == "category"]

EVENT_LABELS = {t: d.label_fr for t, d in EVENT_REGISTRY.items()}

def _names(session: Session) -> dict:
    """The three lookup tables every exploration page needs to turn ids into names."""
    return {
        "companies": CompanyRepository(session).name_map(),
        "suppliers": SupplierRepository(session).name_map(),
        "products": ProductRepository(session).name_map(),
    }


def _not_found(request: Request, title: str, message: str, run_id: int | None):
    return templates.TemplateResponse(
        "not_found.html",
        {"request": request, "title": title, "message": message, "run_id": run_id},
        status_code=404,
    )


def _group_sales_by_product(sales: list, product_names: dict, company_names: dict) -> list[dict]:
    """
    A tick holds dozens of customer sales — one line each would be unreadable.
    They are grouped by product, each group keeping the individual sales so the
    page can unfold them: that is where the per-company margins become visible.
    """
    grouped: dict[int, dict] = {}
    for sale in sales:
        entry = grouped.setdefault(sale.product_id, {
            "product_id": sale.product_id,
            "product_name": product_names.get(sale.product_id, f"#{sale.product_id}"),
            "units": 0,
            "total": 0.0,
            "sellers": [],
        })
        entry["units"] += sale.quantity
        entry["total"] += sale.quantity * sale.unit_price
        entry["sellers"].append({
            "id": sale.seller_id,
            "name": company_names.get(sale.seller_id, f"#{sale.seller_id}"),
            "quantity": sale.quantity,
            "unit_price": sale.unit_price,
        })

    for entry in grouped.values():
        entry["total"] = round(entry["total"], 2)
        entry["sellers"].sort(key=lambda s: s["quantity"], reverse=True)
    return sorted(grouped.values(), key=lambda e: e["total"], reverse=True)


@router.get("/explore", response_class=HTMLResponse)
def explore_page(request: Request, session: Session = Depends(get_session)):
    """Entry point of the exploration: the most recent ticks of the current run."""
    run_id = _explored_run_id(session)
    tick_repo = TickRepository(session)
    ticks = tick_repo.get_recent(limit=40, run_id=run_id) if run_id else []
    return templates.TemplateResponse(
        "explore.html",
        {
            "request": request,
            "ticks": ticks,
            "run_id": run_id,
            "is_live": simulation_state.current_run_id is not None,
            "current_tick": tick_repo.current_tick_number(run_id=run_id) if run_id else 0,
        },
    )


@router.get("/ticks/{tick_number}", response_class=HTMLResponse)
def tick_page(tick_number: int, request: Request, session: Session = Depends(get_session)):
    """
    Everything that happened during one tick.

    Read-only: every piece of data already existed, it simply had no door.
    """
    run_id = _explored_run_id(session)
    tick = TickRepository(session).get_by_number(tick_number, run_id=run_id) if run_id else None
    if tick is None:
        return _not_found(
            request,
            f"Tick {tick_number} introuvable",
            "Ce tick n'existe pas dans la partie consultée.",
            run_id,
        )

    transactions = TransactionRepository(session).get_by_tick(tick_number, run_id=run_id)
    names = _names(session)

    purchases = presenters.transaction_rows(
        [t for t in transactions if t.type == TransactionType.B2B], names
    )
    sales = [t for t in transactions if t.type == TransactionType.B2C]

    previous_tick, next_tick = TickRepository(session).neighbours(tick_number, run_id=run_id)

    return templates.TemplateResponse(
        "tick.html",
        {
            "request": request,
            "tick": tick,
            "run_id": run_id,
            "is_live": simulation_state.current_run_id is not None,
            "duration_ms": round((tick.ended_at - tick.started_at).total_seconds() * 1000, 1),
            "purchases": purchases,
            "sales_by_product": _group_sales_by_product(
                sales, names["products"], names["companies"]
            ),
            "sales_count": len(sales),
            "events": EventRepository(session).get_by_start_tick(tick_number, run_id=run_id),
            "event_labels": EVENT_LABELS,
            "charges": CompanyChargeRepository(session).get_by_tick(tick_number, run_id=run_id),
            "journal": SimulationLogRepository(session).get_by_tick(tick_number, run_id=run_id),
            "previous_tick": previous_tick,
            "next_tick": next_tick,
        },
    )


@router.get("/transactions/{transaction_id}", response_class=HTMLResponse)
def transaction_page(
    transaction_id: int, request: Request, session: Session = Depends(get_session)
):
    """
    One exchange, and why it cost that much.

    A price alone says nothing: the page puts it next to the product's base
    price, the company's own margin, and the events in force at that tick.
    """
    run_id = _explored_run_id(session)
    repo = TransactionRepository(session)
    transaction = repo.get_by_id(transaction_id, run_id=run_id) if run_id else None
    if transaction is None:
        return _not_found(
            request,
            f"Transaction {transaction_id} introuvable",
            "Cette transaction n'existe pas dans la partie consultée.",
            run_id,
        )

    names = _names(session)
    row = presenters.transaction_rows([transaction], names)[0]
    product = ProductRepository(session).get_by_id(transaction.product_id)
    company = CompanyRepository(session).get_by_id(row["company_id"])

    explanation = presenters.price_explanation(transaction, product, company)

    # Events in force on this product (directly or through its category) at that tick
    active = EventRepository(session).get_active_at_tick(transaction.tick_number, run_id=run_id)
    related_events = [
        e for e in active
        if (e.type in PRODUCT_EVENT_TYPES and e.target_id == transaction.product_id)
        or (e.type in CATEGORY_EVENT_TYPES and product and e.target_id == product.category_id)
    ]

    return templates.TemplateResponse(
        "transaction.html",
        {
            "request": request,
            "run_id": run_id,
            "is_live": simulation_state.current_run_id is not None,
            "t": row,
            "created_at": transaction.created_at,
            "product": product,
            "company": company,
            "explanation": explanation,
            "events": related_events,
            "event_labels": EVENT_LABELS,
        },
    )


@router.get("/companies/{company_id}", response_class=HTMLResponse)
def company_page(
    company_id: int, request: Request, page: int = 1,
    session: Session = Depends(get_session),
):
    """
    The life of one company: what it owns, what it moved, what it paid.

    Purchases and sales are shown as a single stream, like an account statement —
    one list, one pagination, and the order in which things actually happened.
    """
    run_id = _explored_run_id(session)
    company = CompanyRepository(session).get_by_id(company_id)
    if company is None:
        return _not_found(
            request, f"Entreprise {company_id} introuvable",
            "Cette entreprise n'existe pas — elle a pu être supprimée entre deux parties.",
            run_id,
        )

    repo = TransactionRepository(session)
    purchases = repo.summary_for_company(company_id, "buyer", run_id=run_id)
    sales = repo.summary_for_company(company_id, "seller", run_id=run_id)
    charge_repo = CompanyChargeRepository(session)
    charges_summary = charge_repo.summary_for_company(company_id, run_id=run_id)

    # Courbe du résultat cumulé : les flux commerciaux et les charges, découpés
    # sur exactement les mêmes paquets de ticks pour pouvoir s'additionner.
    result_chart = None
    plan = presenters.bucket_plan(*repo.tick_bounds_for_company(company_id, run_id=run_id))
    if plan:
        first, size, count = plan
        trade = repo.trade_flow_for_company(company_id, first, size, run_id=run_id)
        charged = charge_repo.charges_by_bucket(company_id, first, size, run_id=run_id)
        flows = [
            (tick, value - charged.get(index, 0.0))
            for index, (tick, value) in enumerate(
                presenters.to_points(trade, first, size, count, default=0.0)
            )
        ]
        result_chart = presenters.company_result_chart(
            list(zip(
                [tick for tick, _ in flows],
                presenters.cumulative([value for _, value in flows]),
            ))
        )

    pager = presenters.pagination(page, purchases["count"] + sales["count"])
    movements = repo.get_movements_for_company(
        company_id, limit=pager["size"], offset=pager["offset"], run_id=run_id
    )

    names = _names(session)
    inventory = sorted(
        (
            {
                "product_id": pid,
                "product": names["products"].get(pid, f"#{pid}"),
                "quantity": qty,
            }
            for pid, qty in company.inventory.items() if qty > 0
        ),
        key=lambda i: i["quantity"], reverse=True,
    )

    return templates.TemplateResponse(
        "company.html",
        {
            "request": request,
            "run_id": run_id,
            "is_live": simulation_state.current_run_id is not None,
            "company": company,
            "purchases": purchases,
            "sales": sales,
            "charges_summary": charges_summary,
            # Money in minus money out: what this company actually earned so far
            "net": presenters.company_result(sales, purchases, charges_summary),
            "inventory": inventory,
            "inventory_units": company.total_inventory_units(),
            "movements": presenters.transaction_rows(movements, names),
            "charges": charge_repo.get_for_company(company_id, run_id=run_id, limit=20),
            "result_chart": result_chart,
            "pager": pager,
        },
    )


@router.get("/products/{product_id}", response_class=HTMLResponse)
def product_page(
    product_id: int, request: Request, page: int = 1,
    session: Session = Depends(get_session),
):
    """
    One product across the whole game: what it cost, what it sold for, who
    handled it, and every event that hit it.
    """
    run_id = _explored_run_id(session)
    product = ProductRepository(session).get_by_id(product_id)
    if product is None:
        return _not_found(
            request, f"Produit {product_id} introuvable",
            "Ce produit n'existe pas dans le catalogue.",
            run_id,
        )

    repo = TransactionRepository(session)
    summary = repo.summary_for_product(product_id, run_id=run_id)
    rankings = repo.companies_for_product(product_id, run_id=run_id)

    # Courbe des prix : une moyenne par paquet de ticks, de chaque côté du marché
    price_chart = None
    plan = presenters.bucket_plan(*repo.tick_bounds_for_product(product_id, run_id=run_id))
    if plan:
        first, size, count = plan
        series = repo.price_series_for_product(product_id, first, size, run_id=run_id)
        price_chart = presenters.product_price_chart(
            presenters.to_points(series["purchases"], first, size, count),
            presenters.to_points(series["sales"], first, size, count),
        )

    pager = presenters.pagination(page, summary["purchases"]["count"] + summary["sales"]["count"])
    transactions = repo.get_for_product(
        product_id, limit=pager["size"], offset=pager["offset"], run_id=run_id
    )

    names = _names(session)
    for group in rankings.values():
        for entry in group:
            entry["company"] = names["companies"].get(
                entry["company_id"], f"#{entry['company_id']}"
            )

    event_repo = EventRepository(session)
    events = event_repo.get_by_target(product_id, PRODUCT_EVENT_TYPES, run_id=run_id)
    events += event_repo.get_by_target(product.category_id, CATEGORY_EVENT_TYPES, run_id=run_id)
    events.sort(key=lambda e: e.start_tick, reverse=True)

    category = ProductCategoryRepository(session).get_by_id(product.category_id)

    return templates.TemplateResponse(
        "product.html",
        {
            "request": request,
            "run_id": run_id,
            "is_live": simulation_state.current_run_id is not None,
            "product": product,
            "category": category,
            "summary": summary,
            "rankings": rankings,
            "transactions": presenters.transaction_rows(transactions, names),
            "events": events[:50],
            "event_labels": EVENT_LABELS,
            "price_chart": price_chart,
            "pager": pager,
        },
    )


@router.get("/observability", response_class=HTMLResponse)
def observability_page(request: Request):
    """Embeds the Grafana dashboard (kiosk mode) inside the TradeSim UI."""
    base = settings.grafana_url.rstrip("/")
    return templates.TemplateResponse(
        "observability.html",
        {
            "request": request,
            "grafana_url": base,
            "dashboard_url": (
                f"{base}/d/{settings.grafana_dashboard_uid}/tradesim"
                "?kiosk&theme=light&from=now-15m&to=now&refresh=5s"
            ),
        },
    )
