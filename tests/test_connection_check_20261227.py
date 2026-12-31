"""connection-check guards (2026-12-27): connection residual shapes
fail closed, nothing echoes. Probe-proven defects: container space
repr rode the IPC envelope, unhashable/unknown method crashed/echoed,
bare-string params crashed, secret params rode, non-mapping
response/error crashed, container error repr echoed, transport and
sidecar exceptions echoed raw, garbage sidecar envelope reached the
sidecar, non-mapping outcome crashed, lookup garbage platform
crashed and unknown echoed, spread garbage crashed and secret keys
rode, tampered meet probe faked configured and rode raw fields.
"""
from __future__ import annotations

import pytest

import src.integrations.connections as conn
from src.dual_engine import connections_status_judgement as m

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"secret": S}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    for bad_method in (["x"], "nope-" + S, None, 7):
        with pytest.raises(m.ConnectionsStatusContractError) as ei:
            m.build_request(bad_method, "global_legacy", {})
        assert S not in str(ei.value)
    with pytest.raises(m.ConnectionsStatusContractError):
        m.build_request("connections_status", "global_legacy", "abc")
    req = m.build_request(
        "connections_status", "global_legacy",
        {"api_key": S, "phase": "meet"})
    assert req["params"] == {"phase": "meet"}
    with pytest.raises(Exception) as ei:
        m.build_request("connections_status", "x" * 100000, {})
    assert "x" * 100 not in str(ei.value)
    with pytest.raises(Exception) as ei:
        m.build_request("connections_status", {"secret": S}, {})
    assert S not in str(ei.value)


def test_unwrap_judged_and_refusal_typed():
    for bad in ("x", None, 7, []):
        with pytest.raises(m.ConnectionsStatusContractError):
            m.unwrap_response(bad)
    with pytest.raises(m.ConnectionsStatusContractError) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": {"secret": S}, "message": ["x", S]}})
    assert S not in str(ei.value)
    with pytest.raises(m.ConnectionsStatusContractError) as ei:
        m.unwrap_response({"ok": False, "error": "boom-" + S})
    assert S not in str(ei.value)
    with pytest.raises(m.ConnectionsStatusRefusalError) as ei:
        m.unwrap_response({"ok": False, "error": {
            "name": "ConnectionsStatusCoreError", "reason": "bad_facts",
            "message": "refused", "params": {"api_key": S, "phase": "x"}}})
    assert ei.value.reason == "bad_facts"
    assert ei.value.params == {"phase": "x"}
    assert m.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_fail_closed():
    def boom(req):
        raise RuntimeError("boom-" + S)
    client = m.ConnectionsStatusClient(boom)
    with pytest.raises(Exception) as ei:
        client.call("connections_status", "global_legacy", {})
    assert S not in str(ei.value)

    calls = []

    class Sidecar:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": 1}

    transport = m.sidecar_transport(Sidecar())
    for garbage in (
        {"space_id": {"secret": S}, "method": "evil-" + S,
         "params": {"api_key": S}},
        {"space_id": "global_legacy", "method": ["x"], "params": {}},
        {"space_id": "global_legacy",
         "method": "connections_status", "params": "abc"},
        "not-a-mapping",
    ):
        with pytest.raises(Exception) as ei:
            transport(garbage)
        assert S not in str(ei.value)
    assert calls == []

    class BadOutcome:
        def call(self, *a, **k):
            return "notmap"

    with pytest.raises(Exception):
        m.sidecar_transport(BadOutcome())({
            "space_id": "global_legacy",
            "method": "connections_status", "params": {}})

    class BoomSidecar:
        def call(self, *a, **k):
            raise RuntimeError("boom-" + S)

    with pytest.raises(Exception) as ei:
        m.sidecar_transport(BoomSidecar())({
            "space_id": "global_legacy",
            "method": "connections_status", "params": {}})
    assert S not in str(ei.value)


def test_judge_bare_params_neutral():
    with pytest.raises(m.ConnectionsStatusContractError) as ei:
        m.judge("connections_status", "global_legacy", "abc")
    assert "dictionary update" not in str(ei.value)


def test_lookup_garbage_neutral(monkeypatch):
    monkeypatch.setattr(
        conn, "connection_statuses", lambda: [{"platform": "gmail"}])
    monkeypatch.setattr(conn, "_judge", lambda p: {"index": None})
    for bad in ({"secret": S}, 123, None, "nope-" + S, "x" * 100000):
        with pytest.raises(KeyError) as ei:
            conn.connection_status(bad)
        assert S not in str(ei.value)
        assert "x" * 100 not in str(ei.value)


def test_spread_and_meet_tampered(monkeypatch):
    assert conn._spread_items("abc") == []
    assert conn._spread_items(None) == []
    items = conn._spread_items(
        {("k", S): 1, "api_key": S, "configured": True,
         "nested": {"token": S, "ok": 1}})
    flat = repr(items)
    assert S not in flat
    assert ("configured", True) in items

    monkeypatch.setattr(conn, "google_status", lambda: {
        "configured": "false", "missing": "abc",
        "setup_steps": [{"secret": S}, "step"]})
    seen = {}

    def fake_judge(params):
        seen.update(params)
        return {
            "slots": ["configured", "status", "missing", "setup_steps"],
            "status": "not_configured", "missing_kind": "default",
        }

    monkeypatch.setattr(conn, "_judge", fake_judge)
    meet = conn.meet_status()
    assert meet["configured"] is False
    assert S not in repr(meet)
    assert seen["status_configured"] is False

    monkeypatch.setattr(conn, "google_status", lambda: "garbage")
    meet = conn.meet_status()
    assert meet["configured"] is False
