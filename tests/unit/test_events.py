"""Unit tests — event definitions and registry."""

import pytest

from app.domain.enums import EventType
from app.events.definitions import (
    EVENT_REGISTRY,
    get_definition,
    immediate_event_types,
    ongoing_event_types,
)


def test_registry_contains_all_v1_types():
    assert len(EVENT_REGISTRY) == 7
    for event_type in EventType:
        assert event_type in EVENT_REGISTRY


def test_ongoing_events():
    ongoing = ongoing_event_types()
    assert EventType.PRODUCT_INFLATION in ongoing
    assert EventType.CATEGORY_INFLATION in ongoing
    assert EventType.PRODUCT_EMBARGO in ongoing
    assert EventType.CATEGORY_EMBARGO in ongoing
    assert EventType.PRODUCT_UNAVAILABILITY in ongoing


def test_immediate_events():
    immediate = immediate_event_types()
    assert EventType.PRODUCT_STOCK_DROP in immediate
    assert EventType.CATEGORY_STOCK_DROP in immediate


def test_stock_drop_is_not_ongoing():
    d = get_definition(EventType.PRODUCT_STOCK_DROP)
    assert d.is_ongoing is False


def test_product_inflation_targets_product():
    d = get_definition(EventType.PRODUCT_INFLATION)
    assert d.targets == "product"


def test_category_inflation_targets_category():
    d = get_definition(EventType.CATEGORY_INFLATION)
    assert d.targets == "category"


def test_embargo_has_positive_duration():
    d = get_definition(EventType.PRODUCT_EMBARGO)
    assert d.default_duration > 0


def test_unavailability_shorter_than_embargo():
    embargo = get_definition(EventType.PRODUCT_EMBARGO).default_duration
    unavail = get_definition(EventType.PRODUCT_UNAVAILABILITY).default_duration
    assert unavail <= embargo
