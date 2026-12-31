"""Center-status judgement sole authority is the TS core
(dual252 A): src/integrations/center_status.py judges
through sidecar/src/center-status-judgement.ts via the
resident test transport injected in conftest; only typed
facts cross IPC and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.dual_engine.center_status_judgement as contract
from src.integrations import connect_apps
from src.integrations.center_status import (
    center_connected,
    connection_status_dict,
)


def test_connected_none_center_and_probe(monkeypatch):
    calls = []

    def probe(center, service_id, space_id):
        calls.append((service_id, space_id))
        return "yes"

    monkeypatch.setattr(connect_apps, "account_connected", probe)
    assert center_connected(None, "github") is False
    assert calls == []
    # Probe result passes through as-is, never coerced to bool.
    assert center_connected(object(), "github", "sp1") == "yes"
    assert calls == [("github", "sp1")]


def test_connected_probe_error_collapses_false(monkeypatch):
    def probe(center, service_id, space_id):
        raise ValueError("boom")

    monkeypatch.setattr(connect_apps, "account_connected", probe)
    assert center_connected(object(), "notion") is False


def test_status_dict_skeleton_and_identity():
    missing = ["connctr/slack"]
    steps = ["step"]
    out = connection_status_dict(
        1, route_label="L", source="s",
        missing=missing, setup_steps=steps)
    assert out == {
        "configured": 1,
        "status": "configured",
        "route": "official_api",
        "route_label": "L",
        "risk": "low",
        "source": "s",
        "missing": missing,
        "setup_steps": steps,
    }
    assert out["missing"] is missing
    assert out["setup_steps"] is steps
    out2 = connection_status_dict(
        "", route_label="L", source="",
        missing=[], setup_steps=[])
    assert out2["status"] == "not_configured"
    assert out2["configured"] == ""


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        center_connected(None, "github")
    with pytest.raises(contract.SidecarUnavailableError):
        connection_status_dict(
            True, route_label="L", source="s",
            missing=[], setup_steps=[])
