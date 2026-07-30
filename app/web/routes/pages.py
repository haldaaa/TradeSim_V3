from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config.settings import settings

templates = Jinja2Templates(directory="app/web/templates")
router = APIRouter(tags=["pages"])


@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/config", response_class=HTMLResponse)
def config_page(request: Request):
    return templates.TemplateResponse("config.html", {"request": request})


@router.get("/rules", response_class=HTMLResponse)
def rules_page(request: Request):
    return templates.TemplateResponse("rules.html", {"request": request})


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
