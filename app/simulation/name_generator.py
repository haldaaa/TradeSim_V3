"""
Name generator for dynamic entity creation.
All names are drawn from these lists — no external dependency.
"""

import random

_SUPPLIER_PREFIXES = [
    "Atlas", "Boréal", "Cascade", "Delta", "Éclat", "Forja", "Granit",
    "Horizon", "Ibex", "Jade", "Kappa", "Lumex", "Mercure", "Nova",
    "Orbit", "Prism", "Quartz", "Relta", "Solva", "Terra",
]

_SUPPLIER_SUFFIXES = [
    "Supply", "Distribution", "Logistics", "Group", "Trade", "Commerce",
    "Partners", "Industries", "Solutions", "Network",
]

_COMPANY_FIRST = [
    "Argent", "Bleu", "Citron", "Dune", "Éden", "Faro", "Gala",
    "Halo", "Ivor", "Jade", "Kora", "Luna", "Mira", "Nord",
    "Opal", "Peak", "Rivo", "Sola", "Tara", "Vera",
]

_COMPANY_LAST = [
    "Commerce", "Market", "Trading", "Retail", "Store", "Shop",
    "Exchange", "Goods", "Ventures", "Corp",
]

_used_supplier_names: set[str] = set()
_used_company_names: set[str] = set()


def generate_supplier_name() -> str:
    for _ in range(100):
        name = f"{random.choice(_SUPPLIER_PREFIXES)} {random.choice(_SUPPLIER_SUFFIXES)}"
        if name not in _used_supplier_names:
            _used_supplier_names.add(name)
            return name
    return f"Supplier-{random.randint(1000, 9999)}"


def generate_company_name() -> str:
    for _ in range(100):
        name = f"{random.choice(_COMPANY_FIRST)} {random.choice(_COMPANY_LAST)}"
        if name not in _used_company_names:
            _used_company_names.add(name)
            return name
    return f"Company-{random.randint(1000, 9999)}"


def reset_used_names() -> None:
    """Call on simulation reset (Stop) so names can be reused."""
    _used_supplier_names.clear()
    _used_company_names.clear()
