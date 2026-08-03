"""
Optional gameplay rules — registry and plug-in machinery.

An optional rule is a piece of market behaviour that can be switched on or off
while a simulation is running, AND removed from the codebase without breaking
anything. That second property is what this module exists for.

How it works
------------
The engine never names a rule. At certain points of the tick cycle it says
"run whatever is plugged in here" (see `HOOK_*` constants), and each rule
declares where it plugs in. A rule therefore lives in exactly one file:

    app/simulation/rules/<my_rule>.py

which describes itself and registers itself at import time. Deleting that file
removes the rule entirely — no other file mentions it.

This registry is also the single source of truth for the UI: the configuration
page builds its controls from it, the rules page builds its documentation from
it, and /metrics exposes the on/off state of every rule.
"""

from collections.abc import Callable
from dataclasses import dataclass, field


# --- Hook points --------------------------------------------------------------
# Where a rule can plug into the tick cycle. Add a constant here and a matching
# `run_rules_at(...)` call in the engine to open a new insertion point.

HOOK_AFTER_RESTOCK = "after_restock"      # suppliers restocked, before purchases
HOOK_AFTER_PURCHASES = "after_purchases"  # B2B done, before customer consumption
HOOK_AFTER_SALES = "after_sales"          # B2C done, before events and bankruptcies
HOOK_END_OF_TICK = "end_of_tick"          # everything settled, before logging

HOOK_LABELS: dict[str, str] = {
    HOOK_AFTER_RESTOCK: "Après le ravitaillement des fournisseurs",
    HOOK_AFTER_PURCHASES: "Après les achats des entreprises",
    HOOK_AFTER_SALES: "Après les ventes aux clients, avant le contrôle des faillites",
    HOOK_END_OF_TICK: "En fin de tick",
}


# --- Categories ---------------------------------------------------------------
# A rule belongs to exactly one family. Used to group the UI and label metrics.

CATEGORY_ECONOMY = "economy"          # Money flows: costs, taxes, credit
CATEGORY_SUPPLY = "supply"            # Suppliers: production, delays
CATEGORY_DEMAND = "demand"            # Customer market behaviour
CATEGORY_COMPETITION = "competition"  # Company against company
CATEGORY_CHAOS = "chaos"              # Events and disruptions
CATEGORY_LIFECYCLE = "lifecycle"      # Births and deaths of entities

CATEGORY_LABELS: dict[str, str] = {
    CATEGORY_ECONOMY: "Économie",
    CATEGORY_SUPPLY: "Offre",
    CATEGORY_DEMAND: "Demande",
    CATEGORY_COMPETITION: "Concurrence",
    CATEGORY_CHAOS: "Chaos",
    CATEGORY_LIFECYCLE: "Démographie",
}


@dataclass(frozen=True)
class OptionalRule:
    id: str                      # Stable technical identifier (metric label)
    category: str                # One of the CATEGORY_* constants
    label: str                   # Human-readable name (UI)
    description: str             # One sentence, displayed in the UI
    hook: str                    # One of the HOOK_* constants
    enabled_setting: str         # Settings field that switches it on/off
    handler: Callable            # What actually runs. Signature:
                                 #   (session, tick_number, run_id) -> Any
    # Settings the rule reads, each with what it does — the UI renders this
    # as-is, so a new rule never requires touching a template.
    parameters: dict[str, str] = field(default_factory=dict)
    reversible: bool = True      # Can it be switched off mid-run without damage?

    @property
    def parameter_settings(self) -> tuple[str, ...]:
        return tuple(self.parameters)

    @property
    def hook_label(self) -> str:
        return HOOK_LABELS.get(self.hook, self.hook)


RULE_REGISTRY: dict[str, OptionalRule] = {}


def register_rule(rule: OptionalRule) -> OptionalRule:
    """
    Called by a rule module at import time. Refuses duplicates and unknown
    hooks, so a typo fails loudly at startup rather than silently doing nothing.
    """
    if rule.id in RULE_REGISTRY:
        raise ValueError(f"Optional rule already registered: {rule.id}")
    if rule.hook not in HOOK_LABELS:
        raise ValueError(f"Unknown hook '{rule.hook}' for rule '{rule.id}'")
    if rule.category not in CATEGORY_LABELS:
        raise ValueError(f"Unknown category '{rule.category}' for rule '{rule.id}'")
    RULE_REGISTRY[rule.id] = rule
    return rule


def get_rule(rule_id: str) -> OptionalRule:
    return RULE_REGISTRY[rule_id]


def is_rule_enabled(rule_id: str) -> bool:
    """Read the current on/off state of a rule from the live settings."""
    from app.config.settings import settings

    rule = RULE_REGISTRY[rule_id]
    return bool(getattr(settings, rule.enabled_setting, False))


def rules_at(hook: str) -> list[OptionalRule]:
    """Every rule plugged into this hook, enabled or not."""
    return [rule for rule in RULE_REGISTRY.values() if rule.hook == hook]


def rules_by_category() -> dict[str, list[OptionalRule]]:
    """Group the registry by category — used to lay out the UI."""
    grouped: dict[str, list[OptionalRule]] = {}
    for rule in RULE_REGISTRY.values():
        grouped.setdefault(rule.category, []).append(rule)
    return grouped
