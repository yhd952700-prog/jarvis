"""Dual-engine 223A: connections status judgement TS sole authority."""
from __future__ import annotations

import pytest

import src.integrations.connections as conn
from src.dual_engine.connections_status_judgement import build_request


def test_contract_shape():
    request = build_request(
        "connections_status", "global_legacy", {"phase": "statuses"})
    assert request["method"] == "connections_status"
    assert request["space_id"] == "global_legacy"


def _patch(monkeypatch, google):
    monkeypatch.setattr(conn, "google_status", lambda: dict(google))
    monkeypatch.setattr(
        conn, "github_status",
        lambda: {"configured": True, "status": "configured"})
    monkeypatch.setattr(
        conn, "whatsapp_status",
        lambda: {"configured": False, "status": "not_configured"})
    monkeypatch.setattr(
        conn, "slack_status",
        lambda: {"configured": False, "status": "not_configured"})


def test_seven_platforms_order_and_meet_derivation(monkeypatch):
    _patch(monkeypatch, {
        "configured": False, "status": "not_configured",
        "missing": ["GOOGLE_TOKEN"], "setup_steps": ["step"],
    })
    entries = conn.connection_statuses()
    assert [e["platform"] for e in entries] == [
        "gmail", "calendar", "github", "whatsapp",
        "slack", "meet", "jiefuai",
    ]
    meet = entries[5]
    assert meet["configured"] is False
    assert meet["status"] == "not_configured"
    assert meet["missing"] == ["GOOGLE_TOKEN"]
    assert meet["bot_joins_meeting"] is False
    assert meet["setup_steps"] == ["step"]
    assert entries[0]["capabilities"][0] == "读新邮件"
    assert entries[6]["status"] == "preset_only"
    assert entries[6]["verified"] is False


def test_lookup_normalizes_and_keyerror(monkeypatch):
    _patch(monkeypatch, {
        "configured": True, "status": "configured",
        "missing": [], "setup_steps": [],
    })
    assert conn.connection_status(" GitHub ")["platform"] == "github"
    meet = conn.meet_status()
    assert meet["status"] == "configured"
    assert meet["missing"] == []
    with pytest.raises(KeyError):
        conn.connection_status("nope")
    assert conn.jiefuai_status()["route"] == "official_api"
