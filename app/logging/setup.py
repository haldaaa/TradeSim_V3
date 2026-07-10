"""
Logging setup — structlog with JSON output.

Two loggers:
  - tech_logger  : infrastructure (startup, DB, errors, runner lifecycle)
  - business_logger : simulation events (ticks, transactions, events, entities)

Both output structured JSON lines — ready for log aggregation (Loki, ELK, etc.).
Call configure_logging() once at app startup.
"""

import logging
import sys

import structlog

from app.config.settings import settings


def configure_logging() -> None:
    """Configure structlog and stdlib logging. Call once at startup."""

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    # --- stdlib handler (structlog writes through it) ---
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)

    logging.basicConfig(
        format="%(message)s",
        level=log_level,
        handlers=[handler],
    )

    # --- structlog processors ---
    shared_processors: list = [
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=shared_processors + [
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_tech_logger() -> structlog.BoundLogger:
    """Logger for infrastructure and technical events."""
    return structlog.get_logger("tech")


def get_business_logger() -> structlog.BoundLogger:
    """Logger for simulation domain events (ticks, transactions, entity changes)."""
    return structlog.get_logger("business")
