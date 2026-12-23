"""Dual-engine 224A: computer status judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.computer_status_judgement import build_request
from src.integrations.rakazo.computer_status import to_computer_status


def test_contract_shape():
    request = build_request(
        "computer_status", "global_legacy", {"phase": "status"})
    assert request["method"] == "computer_status"
    assert request["space_id"] == "global_legacy"


def test_state_normalisation_and_screen():
    status = to_computer_status("bot-1", {
        "id": "pc-1", "kind": "local", "state": "quarantined",
        "scope": "team", "controlHolder": "bot",
        "controlBotId": "bot-1", "screenWidth": 1920,
        "screenHeight": 1080, "homeRevision": "r7",
        "canUpdate": True, "terminalAvailable": False,
    }, work={"busyBotName": "Mia", "takeoverRequested": True,
             "takeoverUserId": "owner"}, viewer_id="owner")
    assert list(status) == [
        "botId", "mode", "kind", "state", "controlHolder",
        "controlBotId", "takeoverRequested", "screenAvailable",
        "screenWidth", "screenHeight", "homeRevision", "busyBotName",
        "canUpdate", "terminalAvailable", "computerId"]
    assert status["state"] == "error"
    assert status["mode"] == "team"
    assert status["screenAvailable"] is False
    assert status["takeoverRequested"] is True
    assert status["computerId"] == "pc-1"

    maintenance = to_computer_status("bot-1", {
        "state": "running", "maintenanceId": "m-1", "scope": "bot"})
    assert maintenance["state"] == "booting"
    assert maintenance["mode"] == "dedicated"
    assert maintenance["screenAvailable"] is False

    running = to_computer_status(
        "bot-1", {"state": "suspending"}, shared=True)
    assert running["state"] == "running"
    assert running["screenAvailable"] is True
    assert running["shared"] is True
    assert running["screenWidth"] == 1280
    assert running["controlHolder"] == "none"

    stopped = to_computer_status("bot-1", None)
    assert stopped["state"] == "stopped"
    assert stopped["mode"] == "team"
    assert stopped["kind"] == "local"
    assert "computerId" not in stopped
    assert "shared" not in stopped

    unknown = to_computer_status("bot-1", {"state": "mystery"})
    assert unknown["state"] == "stopped"


def test_takeover_privacy_and_disk_warning():
    work = {"busyBotName": None, "takeoverRequested": True,
            "takeoverUserId": "owner"}
    other = to_computer_status(
        "bot-1", {"state": "running"}, work=work, viewer_id="guest")
    assert other["takeoverRequested"] is False
    anon = to_computer_status(
        "bot-1", {"state": "running"}, work=work)
    assert anon["takeoverRequested"] is True

    full = to_computer_status("bot-1", {
        "state": "running", "diskUsedBytes": 95, "diskFreeBytes": 5,
        "diskDismissedPercent": 90})
    assert full["diskFullPercent"] == 95.0
    dismissed = to_computer_status("bot-1", {
        "state": "running", "diskUsedBytes": 95, "diskFreeBytes": 5,
        "diskDismissedPercent": 95})
    assert "diskFullPercent" not in dismissed
    roomy = to_computer_status("bot-1", {
        "state": "running", "diskUsedBytes": 10, "diskFreeBytes": 90})
    assert "diskFullPercent" not in roomy


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.computer_status_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        to_computer_status("bot-1", {"state": "running"})
