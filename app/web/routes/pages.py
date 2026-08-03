from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config.settings import settings
from app.domain.optional_rules import CATEGORY_LABELS, RULE_REGISTRY, is_rule_enabled

templates = Jinja2Templates(directory="app/web/templates")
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


@router.get("/config", response_class=HTMLResponse)
def config_page(request: Request):
    """The optional-rules section is generated — a new rule adds no HTML here."""
    return templates.TemplateResponse(
        "config.html",
        {"request": request, "optional_rules": _rules_for_ui()},
    )


@router.get("/rules", response_class=HTMLResponse)
def rules_page(request: Request):
    """The optional-rules section is generated from the registry — single source of truth."""
    return templates.TemplateResponse(
        "rules.html",
        {"request": request, "optional_rules": _rules_for_ui()},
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
