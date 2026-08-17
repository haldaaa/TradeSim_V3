"""
Catalogue of the tunable settings — what each one means, in plain language.

The configuration page is generated from this file: a setting appears there
because it is described here, with its label, its unit, what it does, and a
CONCRETE example computed from the current values.

The example is a function rather than a fixed sentence, so it stays true when
the settings move: raise the supplier stock cap and the sentence recomputes
"+150 units per product" on its own.

Optional rules are NOT listed here — they carry their own descriptions in their
registry entry (`app/domain/optional_rules.py`), so that a rule stays in a
single file.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional


@dataclass(frozen=True)
class SettingField:
    """One editable input."""
    name: str
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None


@dataclass(frozen=True)
class SettingDoc:
    """
    One line of the configuration form.

    Two fields instead of one means a min/max pair, rendered side by side —
    the two bounds of a single idea should not look like two unrelated settings.
    """
    label: str
    fields: tuple[SettingField, ...]
    unit: str = ""
    description: str = ""
    example: Optional[Callable[[Any], str]] = None


@dataclass(frozen=True)
class SettingGroup:
    title: str
    note: str
    docs: tuple[SettingDoc, ...]


def _pct(value: float) -> str:
    """0.05 -> '5 %'"""
    return f"{value * 100:.0f} %".replace(".0 ", " ")


CATALOG: tuple[SettingGroup, ...] = (

    SettingGroup(
        title="Moteur",
        note="Le rythme de la simulation.",
        docs=(
            SettingDoc(
                label="Durée d'un tick",
                unit="secondes",
                fields=(SettingField("tick_duration_seconds", min=1, max=3600, step=1),),
                description="Temps réel entre deux tours de simulation.",
                example=lambda s: (
                    f"{s.tick_duration_seconds} s → environ "
                    f"{60 // max(s.tick_duration_seconds, 1)} ticks par minute"
                ),
            ),
        ),
    ),

    SettingGroup(
        title="Entreprises",
        note="Comment les entreprises décident d'acheter aux fournisseurs.",
        docs=(
            SettingDoc(
                label="Probabilité d'achat",
                unit="0 à 1",
                fields=(SettingField("company_purchase_probability", min=0, max=1, step=0.05),),
                description="À chaque tick, chaque entreprise tire au sort si elle passe commande.",
                example=lambda s: (
                    f"{s.company_purchase_probability:.2f} → environ "
                    f"{s.company_purchase_probability * 10:.0f} entreprises sur 10 "
                    f"achètent à chaque tick"
                ),
            ),
            SettingDoc(
                label="Quantité commandée",
                unit="unités par produit",
                fields=(
                    SettingField("company_purchase_quantity_min", min=1, step=1),
                    SettingField("company_purchase_quantity_max", min=1, step=1),
                ),
                description="Bornes du tirage au sort de la quantité, pour chaque produit acheté.",
                example=lambda s: (
                    f"entre {s.company_purchase_quantity_min} et "
                    f"{s.company_purchase_quantity_max} unités, soit "
                    f"{(s.company_purchase_quantity_min + s.company_purchase_quantity_max) / 2:.0f} "
                    f"en moyenne par commande"
                ),
            ),
            SettingDoc(
                label="Produits différents par achat",
                unit="maximum",
                fields=(SettingField("company_purchase_products_max", min=1, max=20, step=1),),
                description="Nombre de références distinctes qu'une entreprise prend en une fois.",
                example=lambda s: (
                    f"elle repart avec 1 à {s.company_purchase_products_max} produits différents"
                ),
            ),
            SettingDoc(
                label="Seuil de faillite",
                unit="€",
                fields=(SettingField("company_bankruptcy_threshold", min=0, step=10),),
                description="Budget sous lequel une entreprise est désactivée, définitivement "
                            "pour la partie en cours.",
                example=lambda s: (
                    f"sous {s.company_bankruptcy_threshold:.0f} € elle disparaît — "
                    f"monter ce seuil rend le marché plus dur"
                ),
            ),
        ),
    ),

    SettingGroup(
        title="Fournisseurs",
        note="Les fournisseurs ne meurent jamais, mais leur production est limitée : "
             "c'est ce qui rend la marchandise rare.",
        docs=(
            SettingDoc(
                label="Production par tick",
                unit="unités",
                fields=(SettingField("supplier_production_per_tick", min=0, max=500, step=1),),
                description="Nombre d'unités qu'un fournisseur fabrique à chaque tick, "
                            "pour CHAQUE produit de sa catégorie. C'est une quantité fixe, "
                            "pas un pourcentage : au-delà, les rayons se vident et restent "
                            "vides. La demande mesurée est d'environ 3 unités par produit "
                            "et par tick sur l'ensemble du marché.",
                example=lambda s: (
                    f"{s.supplier_production_per_tick} unités par produit et par tick, "
                    f"soit un plein de {s.supplier_stock_max} unités atteint en "
                    f"{-(-s.supplier_stock_max // max(1, s.supplier_production_per_tick))} ticks "
                    f"si personne n'achète"
                ),
            ),
        ),
    ),

    SettingGroup(
        title="Marché client",
        note="Une masse abstraite de consommateurs — pas de clients individuels.",
        docs=(
            SettingDoc(
                label="Appétit des clients",
                unit="part des stocks, par tick",
                fields=(
                    SettingField("customer_consumption_rate_min", min=0, max=1, step=0.01),
                    SettingField("customer_consumption_rate_max", min=0, max=1, step=0.01),
                ),
                description="Fraction des stocks détenus par les entreprises que le marché "
                            "absorbe à chaque tick, tirée au sort entre ces deux bornes.",
                example=lambda s: (
                    f"le marché avale {_pct(s.customer_consumption_rate_min)} à "
                    f"{_pct(s.customer_consumption_rate_max)} des stocks à chaque tick"
                ),
            ),
        ),
    ),

    SettingGroup(
        title="Création dynamique d'entités",
        note="Le marché se renouvelle : de nouvelles entreprises et de nouveaux fournisseurs "
             "peuvent apparaître en cours de partie.",
        docs=(
            SettingDoc(
                label="Activer la création dynamique",
                fields=(SettingField("dynamic_entity_creation_enabled"),),
                description="Interrupteur général des naissances d'entités.",
                example=lambda s: (
                    "actif : une nouvelle entreprise peut naître à chaque tick "
                    "(5 % de chance), un fournisseur aussi (3 %)"
                    if s.dynamic_entity_creation_enabled
                    else "coupé : le marché ne se renouvelle plus, il ne peut que se vider"
                ),
            ),
        ),
    ),

    SettingGroup(
        title="Événements — intensité",
        note="Les événements perturbent temporairement les prix et les stocks. "
             "Leur activation type par type se règle plus bas.",
        docs=(
            SettingDoc(
                label="Événements simultanés",
                unit="maximum",
                fields=(SettingField("max_concurrent_events", min=0, max=10, step=1),),
                description="Nombre d'événements pouvant être actifs en même temps.",
                example=lambda s: (
                    f"au plus {s.max_concurrent_events} événement(s) actif(s) à la fois"
                    if s.max_concurrent_events else "aucun événement ne peut se déclencher"
                ),
            ),
            SettingDoc(
                label="Intensité de l'inflation",
                unit="multiplicateur de prix",
                fields=(
                    SettingField("inflation_factor_min", min=1.0, max=10.0, step=0.05),
                    SettingField("inflation_factor_max", min=1.0, max=10.0, step=0.05),
                ),
                description="De combien un prix est multiplié quand une inflation frappe "
                            "un produit ou une catégorie.",
                example=lambda s: (
                    f"un Café à 8 € passerait entre "
                    f"{8 * s.inflation_factor_min:.2f} € et {8 * s.inflation_factor_max:.2f} €"
                ),
            ),
            SettingDoc(
                label="Durée d'une inflation",
                unit="ticks",
                fields=(SettingField("inflation_duration_ticks", min=1, step=1),),
                description="Après ce délai, le prix revient exactement à sa valeur de base.",
                example=lambda s: (
                    f"le prix reste majoré {s.inflation_duration_ticks} ticks, "
                    f"soit {s.inflation_duration_ticks * s.tick_duration_seconds} s réelles"
                ),
            ),
            SettingDoc(
                label="Sévérité des baisses de stock",
                unit="part du stock retirée",
                fields=(
                    SettingField("stock_drop_rate_min", min=0, max=1, step=0.05),
                    SettingField("stock_drop_rate_max", min=0, max=1, step=0.05),
                ),
                description="Proportion du stock détruite d'un coup lors d'une baisse de stock. "
                            "L'effet est immédiat, pas étalé dans le temps.",
                example=lambda s: (
                    f"un fournisseur à 400 unités tomberait entre "
                    f"{400 * (1 - s.stock_drop_rate_max):.0f} et "
                    f"{400 * (1 - s.stock_drop_rate_min):.0f} unités"
                ),
            ),
            SettingDoc(
                label="Durée d'un embargo",
                unit="ticks",
                fields=(SettingField("embargo_duration_ticks", min=1, step=1),),
                description="Pendant un embargo, le produit ou la catégorie est inachetable.",
                example=lambda s: (
                    f"inachetable pendant {s.embargo_duration_ticks} ticks"
                ),
            ),
            SettingDoc(
                label="Durée d'une indisponibilité",
                unit="ticks",
                fields=(SettingField("unavailability_duration_ticks", min=1, step=1),),
                description="Même effet qu'un embargo, mais côté offre — c'est le fournisseur "
                            "qui ne peut plus livrer.",
                example=lambda s: (
                    f"indisponible pendant {s.unavailability_duration_ticks} ticks"
                ),
            ),
        ),
    ),
)


def catalogued_settings() -> set[str]:
    """Every setting name described in the catalogue."""
    return {
        field.name
        for group in CATALOG
        for doc in group.docs
        for field in doc.fields
    }
