"""MCP preset status judgement: TS sole authority (dual120 A).

The status judgement of src/mcp_client/presets.py lives in
sidecar/src/mcp-preset.ts; Python only extracts typed facts
(match/enabled/tool-presence/credential-membership booleans)
and refills catalog and tool names locally. Core unavailable
fails closed.
"""
from __future__ import annotations

import pytest

from src.dual_engine import mcp_preset as contract
from src.mcp_client import presets


def test_contract_methods_and_envelope():
    assert "status" in contract.METHODS
    assert "list" in contract.METHODS
    assert "get" in contract.METHODS
    assert "install" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_status_judgement_through_ts_core():
    preset = next(p for p in presets.PRESETS if p["id"] == "github")
    servers = [{"name": "other", "enabled": True},
               {"name": "github", "enabled": True},
               {"name": "github", "enabled": False}]
    discovered = {"github": {"tools": [{"name": "search"}, {"name": ""},
                                       "junk", {"name": "issues"}]}}
    item = presets.preset_status(preset, servers, discovered, set())
    assert item["status"] == "connected"
    assert item["added"] is True
    assert item["enabled"] is True
    assert item["discovered_tools"] == ["search", "issues"]
    assert item["credential_configured"] is False
    assert item["command_line"].startswith("docker run ")
    item = presets.preset_status(preset, servers, discovered, None)
    assert item["credential_configured"] is None
    item = presets.preset_status(
        preset, [{"name": "github", "enabled": False}], {}, set())
    assert item["status"] == "added_disabled"


def test_get_preset_strip_and_unknown():
    assert presets.get_preset("  time ")["id"] == "time"
    assert presets.get_preset("nope") is None
    assert presets.get_preset("") is None
    assert presets.get_preset(None) is None


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        presets.get_preset("time")
    with pytest.raises(contract.SidecarUnavailableError):
        presets.preset_status(presets.PRESETS[0], [], {}, set())
