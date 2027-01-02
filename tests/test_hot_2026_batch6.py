import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.mcp_client.presets import PRESETS

def test_context7_preset_from_cc_switch():
    by_id = {p["id"]: p for p in PRESETS}
    assert len(by_id) == len(PRESETS) == 16
    c = by_id["context7"]
    assert c["command"] == "npx"
    assert c["args"] == ["-y", "@upstash/context7-mcp@4.9.22"]  # batch11 pinned
    assert c["requires_credential"] is False
    assert c["env"] is None

def test_cc_switch_mcp_presets_all_covered():
    ids = {p["id"] for p in PRESETS}
    # cc-switch mcpPresets.ts five: fetch/time/memory/
    # sequential-thinking/context7 (MIT, farion1231/cc-switch)
    assert {"fetch", "time", "memory",
            "sequential-thinking", "context7"} <= ids
