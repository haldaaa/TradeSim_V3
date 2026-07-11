"""API tests — simulation control routes."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app
from app.domain.enums import SimulationStatus
from app.simulation.state import simulation_state

client = TestClient(app)


def reset_state():
    simulation_state.status = SimulationStatus.IDLE
    simulation_state.current_tick = 0
    simulation_state.current_run_id = None
    simulation_state.started_at = None
    simulation_state.paused_at = None


# ── Health ───────────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# ── Simulation controls ───────────────────────────────────────────────────────

def test_start_from_idle():
    """Start transitions state to RUNNING. Mock start_runner with a side_effect
    that actually advances the state (as the real function would)."""
    reset_state()
    with patch(
        "app.api.routes.simulation.start_runner",
        side_effect=lambda s: simulation_state.start(),
    ):
        r = client.post("/api/simulation/start")
    assert r.status_code == 200
    assert r.json()["status"] == "running"


def test_start_when_already_running_returns_409():
    reset_state()
    simulation_state.status = SimulationStatus.RUNNING
    r = client.post("/api/simulation/start")
    assert r.status_code == 409


def test_start_when_paused_returns_409():
    """Starting from PAUSED would create a new run without resetting anything —
    the API must force an explicit resume or stop first."""
    reset_state()
    simulation_state.status = SimulationStatus.PAUSED
    r = client.post("/api/simulation/start")
    assert r.status_code == 409


def test_pause_when_running():
    reset_state()
    simulation_state.status = SimulationStatus.RUNNING
    with patch("app.api.routes.simulation.pause_runner"):
        r = client.post("/api/simulation/pause")
    assert r.status_code == 200
    # pause_runner is mocked — we just verify the route succeeds
    assert r.json()["status"] in ("running", "paused")


def test_pause_when_not_running_returns_409():
    reset_state()
    r = client.post("/api/simulation/pause")
    assert r.status_code == 409


def test_resume_when_paused():
    reset_state()
    simulation_state.status = SimulationStatus.PAUSED
    with patch("app.api.routes.simulation.resume_runner"):
        r = client.post("/api/simulation/resume")
    assert r.status_code == 200
    assert r.json()["status"] in ("paused", "running")


def test_stop_from_running():
    """Stop transitions state to STOPPED. Mock stop_runner with a side_effect
    that actually advances the state (as the real function would)."""
    reset_state()
    simulation_state.status = SimulationStatus.RUNNING
    with patch(
        "app.api.routes.simulation.stop_runner",
        side_effect=lambda s: simulation_state.stop(),
    ):
        r = client.post("/api/simulation/stop")
    assert r.status_code == 200
    assert r.json()["status"] == "stopped"


def test_stop_from_idle_returns_409():
    reset_state()
    r = client.post("/api/simulation/stop")
    assert r.status_code == 409


# ── Config ────────────────────────────────────────────────────────────────────

def test_get_config_returns_expected_fields():
    r = client.get("/api/config")
    assert r.status_code == 200
    data = r.json()
    # Core fields
    assert "tick_duration_seconds" in data
    assert "company_purchase_probability" in data
    # Per-event config fields (Phase 11)
    assert "event_product_inflation_enabled" in data
    assert "event_product_inflation_probability" in data
    assert "event_category_embargo_enabled" in data
    # No legacy field
    assert "event_trigger_probability" not in data
    # Event intensity fields
    assert "inflation_factor_min" in data
    assert "stock_drop_rate_max" in data


def test_update_tick_duration():
    r = client.put("/api/config", json={"tick_duration_seconds": 5})
    assert r.status_code == 200
    assert r.json()["tick_duration_seconds"] == 5
    # Restore
    client.put("/api/config", json={"tick_duration_seconds": 3})


def test_update_per_event_probability():
    r = client.put("/api/config", json={"event_product_inflation_probability": 0.25})
    assert r.status_code == 200
    assert r.json()["event_product_inflation_probability"] == 0.25
    # Restore
    client.put("/api/config", json={"event_product_inflation_probability": 0.10})


def test_update_per_event_toggle():
    r = client.put("/api/config", json={"event_product_embargo_enabled": False})
    assert r.status_code == 200
    assert r.json()["event_product_embargo_enabled"] is False
    # Restore
    client.put("/api/config", json={"event_product_embargo_enabled": True})


def test_config_rejects_invalid_probability():
    r = client.put("/api/config", json={"event_product_inflation_probability": 1.5})
    assert r.status_code == 422


def test_config_rejects_min_gt_max():
    r = client.put("/api/config", json={
        "customer_consumption_rate_min": 0.9,
        "customer_consumption_rate_max": 0.1,
    })
    assert r.status_code == 422


def test_config_rejects_min_gt_current_max_in_separate_request():
    """A partial update must be validated against CURRENT settings:
    sending only min=0.9 (while current max is 0.20) must be rejected."""
    r = client.put("/api/config", json={"customer_consumption_rate_min": 0.9})
    assert r.status_code == 422
    # The setting must be unchanged
    assert client.get("/api/config").json()["customer_consumption_rate_min"] != 0.9
