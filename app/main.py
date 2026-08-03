from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import text

from app.config.settings import settings
from app.logging.setup import configure_logging, get_tech_logger
# Importing this package loads every optional rule found in app/simulation/rules/
# and registers it. Dropping a file there is all it takes to add a rule.
from app.simulation import rules as _optional_rules  # noqa: F401
from app.persistence.database import create_db_and_tables, get_session
from app.persistence.seed import run_seed
from app.version import APP_VERSION


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log = get_tech_logger()

    log.info("tradesim.startup", tick_duration=settings.tick_duration_seconds)
    create_db_and_tables()

    if settings.seed_on_startup_if_empty:
        with next(get_session()) as session:
            seeded = run_seed(session)
            if seeded:
                log.info("tradesim.seed.applied")
            else:
                log.info("tradesim.seed.skipped", reason="db_not_empty")

    yield

    log.info("tradesim.shutdown")


app = FastAPI(
    title="TradeSim",
    description="Artificial market simulation engine",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="app/web/static"), name="static")

templates = Jinja2Templates(directory="app/web/templates")

from app.api.routes import (
    companies, config, events, logs, metrics, simulation, status, transactions,
)
from app.web.routes import pages

app.include_router(pages.router)
app.include_router(simulation.router, prefix="/api")
app.include_router(status.router, prefix="/api")
app.include_router(transactions.router, prefix="/api")
app.include_router(events.router, prefix="/api")
app.include_router(logs.router, prefix="/api")
app.include_router(config.router, prefix="/api")
app.include_router(companies.router, prefix="/api")
app.include_router(metrics.router)


@app.get("/health", tags=["system"])
def health_check():
    """
    System health check.
    Returns db: 'ok' | 'error' and overall status: 'ok' | 'degraded'.
    """
    db_status = "ok"
    try:
        with next(get_session()) as session:
            session.exec(text("SELECT 1"))
    except Exception:
        db_status = "error"

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "db": db_status,
        "tick_duration": settings.tick_duration_seconds,
        "version": APP_VERSION,
    }
