"""
Business log helper — single call, two destinations:
  1. structlog → JSON (machine-readable, observability)
  2. simulation_logs table → human-readable message (displayed in the UI journal)

Usage:
    log_event(session, tick, "info", "Tick 12 terminé — 5 achats, 18 ventes")
    log_event(session, tick, "warning", "⚠ Inflation Café +35% pendant 5 ticks", run_id=42)
"""

from typing import Optional

from sqlmodel import Session

from app.logging.setup import get_business_logger
from app.persistence.repositories.simulation_log_repo import SimulationLogRepository


def log_event(
    session: Session,
    tick_number: int,
    level: str,
    message: str,
    run_id: Optional[int] = None,
    **extra,
) -> None:
    """
    Write a business event to both the JSON logger and the UI journal.

    Args:
        session:     Active DB session
        tick_number: Current tick number
        level:       "info" | "warning" | "error"
        message:     Human-readable message for the UI journal
        run_id:      Current simulation run ID (None for legacy records)
        **extra:     Additional fields for the JSON log only
    """
    # 1 — JSON log (structlog)
    logger = get_business_logger()
    log_fn = {
        "info": logger.info,
        "warning": logger.warning,
        "error": logger.error,
    }.get(level, logger.info)

    log_fn("tradesim.journal", tick=tick_number, message=message, run_id=run_id, **extra)

    # 2 — UI journal (DB)
    SimulationLogRepository(session).add(
        tick_number=tick_number,
        level=level,
        message=message,
        run_id=run_id,
    )
