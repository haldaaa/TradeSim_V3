"""
Optional rules — plug-in loader.

Every module dropped in this folder is imported automatically at startup, which
is when it registers itself (see `app/domain/optional_rules.py`). Consequences:

  - Adding a rule  = adding one file here. Nothing else to edit.
  - Removing a rule = deleting that file. Nothing else breaks.

The engine never imports a rule directly: it calls `run_rules_at(<hook>)` and
whatever is plugged into that hook runs.
"""

import importlib
import pkgutil
from typing import Any, Optional

from sqlmodel import Session

from app.domain.optional_rules import is_rule_enabled, rules_at


def _load_rule_modules() -> None:
    """Import every sibling module so that each one registers its rule."""
    for module in pkgutil.iter_modules(__path__):
        if not module.name.startswith("_"):
            importlib.import_module(f"{__name__}.{module.name}")


_load_rule_modules()


def run_rules_at(
    hook: str,
    session: Session,
    tick_number: int,
    run_id: Optional[int] = None,
) -> dict[str, Any]:
    """
    Run every enabled rule plugged into this hook.

    Returns {rule_id: whatever the rule returned}, so the engine can report what
    happened without knowing which rules exist. A rule that raises is logged and
    skipped: a faulty optional rule must never take the whole tick down with it.
    """
    results: dict[str, Any] = {}

    for rule in rules_at(hook):
        if not is_rule_enabled(rule.id):
            continue
        try:
            results[rule.id] = rule.handler(session, tick_number, run_id=run_id)
        except Exception as exc:  # noqa: BLE001 — one rule must not break the tick
            from app.logging.setup import get_tech_logger
            get_tech_logger().error(
                "tradesim.rule.failed",
                rule=rule.id, hook=hook, tick=tick_number, error=str(exc),
                exc_info=True,
            )

    return results
