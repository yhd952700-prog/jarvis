"""device-check guards (2026-12-27).

Residual device surfaces: registry write faces, connection
producer read faces, cross-device owner/audit/collection,
device session root/rate-limit. Garbage must fail closed:
never fake owner/root/audit, never store NaN/container
identity, one bad row never blocks the rest.
"""
from __future__ import annotations

import math
import types

import pytest


def test_registry_write_faces_judge_now_and_secret():
    from src.gateway import device_registry as r

    data = {"devices": [], "pairing_codes": []}
    dev = r.register_relay_device(
        data, relay_device_id="relay1", name="n",
        principal="alice", now=float("nan"))
    assert math.isfinite(dev["created_at"])
    assert math.isfinite(dev["last_seen_at"])
    with pytest.raises(ValueError):
        r.bind_pairing_claim(
            {"devices": [], "pairing_codes": []},
            relay_device_id="relay2", principal="alice", name="n",
            secret_hash={"secret": "x"}, now=100.0)
    data2 = {"devices": [], "pairing_codes": []}
    dev2, err = r.bind_pairing_claim(
        data2, relay_device_id="relay2", principal="alice", name="n",
        secret_hash="a" * 64, now="bad")
    assert err is None and math.isfinite(dev2["created_at"])
    # garbage jti never counted as revoked
    assert r.revoke_token_jtis({"a": 1}, ["b"]) == 0
    row = {"revoked_at": None, "token_jtis": []}
    r.revoke_device_record(row, now={"x": 1})
    assert math.isfinite(row["revoked_at"])


def test_connection_bad_rows_and_duplicates_never_block():
    from src.gateway import device_connection as c

    out = c.bindings_of({"employee_bindings": [
        {"agent_id": "a1", "space_id": "", "bound_at": {"s": 1}},
        {"agent_id": "a1", "space_id": ""},
    ]})
    assert len(out) == 1 and out[0]["bound_at"] is None
    other = {"device_id": "dev-22222222", "connection_state": "connected",
             "last_seen_at": 99.0,
             "employee_bindings": [{"agent_id": "a1"}]}
    assert c._other_device_online(
        {"devices": ["bad", other]}, {"device_id": "dev-11111111"},
        "a1", 100.0, {}, set()) is True
    assert c._other_device_online(
        {"devices": "bad"}, {}, "a1", 100.0, {}, set()) is False


def test_evaluate_timeouts_bad_row_does_not_block_all(monkeypatch):
    from src.gateway import device_connection as c

    rows = ["bad", {"device_id": "dev-12345678",
                    "connection_state": "connected",
                    "last_seen_at": 0.0, "employee_bindings": []}]
    monkeypatch.setattr(c.device_registry, "load",
                        lambda: {"devices": rows})
    captured = {}

    def fake_mutate(fn):
        data = {"devices": rows}
        fn(data)
        captured["data"] = data

    monkeypatch.setattr(c.device_registry, "mutate", fake_mutate)
    monkeypatch.setattr(c, "_relay_last_seen_map", lambda: {})
    monkeypatch.setattr(c, "_inline_relay_online_ids", lambda: set())
    result = c.evaluate_heartbeat_timeouts(now=100000.0)
    assert result["timed_out"] == ["dev-12345678"]


def test_cross_device_owner_audit_collection_fail_closed(monkeypatch):
    from src.gateway import cross_device as x

    assert x._is_owner(types.SimpleNamespace(is_root="false")) is False
    assert x._is_owner(types.SimpleNamespace(is_root=1)) is False
    assert x._is_owner(types.SimpleNamespace(is_root=True)) is True
    assert x._collection([], available="false")["available"] is False
    assert x._collection([], available=True, total="3")["total"] == 0

    seen = {}

    class Manager:
        def record_event(self, **kw):
            seen.update(kw)
            return "false"

    import src.kernels.identity as ident
    monkeypatch.setattr(ident, "get_identity_manager", lambda: Manager())
    recorded = x._audit_device_event(
        {"a": 1}, {"secret": "x"}, "target1", "ok",
        {"token": {"secret": "y"}, "count": 2})
    assert recorded is False
    assert "secret" not in repr(seen)


def test_device_session_root_and_rate_limit_fail_closed(monkeypatch):
    from src.gateway import device_sessions as s

    class Node:
        principal = "mallory"
        is_root = "false"

    class Manager:
        def account_nodes(self):
            return {"m": Node()}

    import src.kernels.identity as ident
    monkeypatch.setattr(ident, "get_identity_manager", lambda: Manager())
    assert s._root_principal() is None
    assert s._rate_limited({"x": 1}) is True
    assert s._rate_limited("dev-12345678") is False


def test_online_ids_and_notified_shapes(monkeypatch):
    from src.common.device_value import clean_id_list, online_id_set

    assert online_id_set("dev-123") == set()
    assert online_id_set(["dev-123", {"x": 1}, "dev-123", 7]) == {"dev-123"}
    assert clean_id_list("a1") == []
    assert clean_id_list(["a1", {"x": 1}, "a1"]) == ["a1"]
