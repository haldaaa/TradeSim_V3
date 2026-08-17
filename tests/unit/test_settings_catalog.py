"""
Unit tests — the settings catalogue that generates the configuration page.

A setting appears on the page because it is described here, so the catalogue
must stay in step with both the settings object and the config API.
"""

import pytest

from app.api.schemas.simulation import ConfigResponse, ConfigUpdateRequest
from app.config.settings import settings
from app.config.settings_catalog import CATALOG, catalogued_settings


def _all_docs():
    return [doc for group in CATALOG for doc in group.docs]


# ── Consistency with the rest of the application ─────────────────────────────

def test_every_catalogued_setting_exists():
    """Guards against a typo silently producing an input bound to nothing."""
    for name in catalogued_settings():
        assert hasattr(settings, name), name


def test_every_catalogued_setting_is_editable_through_the_api():
    """
    A field shown on the form must be accepted by PUT /api/config — otherwise
    the user edits a value that is silently dropped on save.
    """
    editable = set(ConfigUpdateRequest.model_fields)
    for name in catalogued_settings():
        assert name in editable, name


def test_catalogued_settings_are_returned_by_the_api():
    """The form loads its current values from GET /api/config."""
    returned = set(ConfigResponse.model_fields)
    for name in catalogued_settings():
        assert name in returned, name


# ── Every entry is usable ────────────────────────────────────────────────────

def test_every_entry_is_documented():
    for doc in _all_docs():
        assert doc.label, doc
        assert doc.description, doc.label
        assert doc.fields, doc.label


def test_no_setting_is_described_twice():
    names = [f.name for doc in _all_docs() for f in doc.fields]
    assert len(names) == len(set(names))


def test_pairs_hold_exactly_two_bounds():
    """A doc carries either one setting, or a min/max pair — never three."""
    for doc in _all_docs():
        assert len(doc.fields) in (1, 2), doc.label


def test_groups_are_named():
    for group in CATALOG:
        assert group.title
        assert group.docs


# ── Examples ─────────────────────────────────────────────────────────────────

def test_every_example_renders_against_the_live_settings():
    """An example is computed, so it must survive the real settings object."""
    for doc in _all_docs():
        if doc.example is None:
            continue
        rendered = doc.example(settings)
        assert isinstance(rendered, str) and rendered.strip(), doc.label


def test_examples_reflect_the_current_values():
    """Change a setting, and its example must follow."""
    saved = settings.supplier_production_per_tick
    doc = next(d for d in _all_docs() if d.label == "Production par tick")
    try:
        object.__setattr__(settings, "supplier_production_per_tick", 10)
        rendered = doc.example(settings)
        assert "10 unités" in rendered
        # 500 de stock max rempli 10 par 10 = 50 ticks
        assert str(-(-settings.supplier_stock_max // 10)) in rendered
    finally:
        object.__setattr__(settings, "supplier_production_per_tick", saved)


def test_a_broken_example_would_be_caught_here():
    """Sanity check on the helper itself, not on the data."""
    doc = next(d for d in _all_docs() if d.example is not None)
    with pytest.raises(AttributeError):
        doc.example(object())     # an object without the settings fields fails loudly
