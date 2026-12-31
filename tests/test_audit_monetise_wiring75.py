"""Audit-monetise wiring75: keyring-check (keyring) entry.

keyring (MIT) single exit src.common.os_keyring had no daily entry.
Type "status" and learn whether the OS keychain backend is usable
(Windows Credential Manager / macOS Keychain / Linux Secret
Service) -- status only, never reads or echoes any secret/entry.
Malformed input fails closed 400.
"""
import random

import pytest
from fastapi import HTTPException

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool


def test_keyring_check_in_catalog():
    catalog = get_catalog()
    tools = {t["id"]: t for t in catalog["tools"]}
    assert "keyring-check" in tools
    tool = tools["keyring-check"]
    assert tool["library"] == "keyring"
    assert tool["licence"] == "MIT"
    assert tool["api_connected"] is True
    assert tool["frontend_connected"] is True
    assert catalog["api_pending"] == 0
    assert catalog["total"] == catalog["api_connected"] >= 114
    assert tool["frontend_entry"]["example_text"]


def test_keyring_check_runs_blind_and_fails_closed():
    from src.common.os_keyring import os_keyring_status

    ok = run_tool("keyring-check", TextToolRunRequest(
        text="status", options={}))
    assert ok["result"] == os_keyring_status()
    assert ok["result"]["engine"] == "keyring"
    assert set(ok["result"]) == {"engine", "available", "backend",
                                 "degraded_reason"}

    rng = random.Random(75)
    for _ in range(50):
        text = rng.choice(["status", " status ", "STATUS", "Status"])
        got = run_tool("keyring-check", TextToolRunRequest(
            text=text, options={}))["result"]
        assert got == os_keyring_status()

    for bad_text, bad_options in [
        ("", {}),
        ("get", {}),
        ("read secret", {}),
        ("status", {"x": 1}),
    ]:
        with pytest.raises(HTTPException) as exc:
            run_tool("keyring-check", TextToolRunRequest(
                text=bad_text, options=bad_options))
        assert exc.value.status_code == 400
