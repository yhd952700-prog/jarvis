"""device-check-c guards (2026-12-27).

Residual device surfaces: device_value exact/secret shapes,
registry duplicate-revoked + store strict/bounded/symlink,
connection bindings/validate, relay secret file, root hooks.
Garbage fails closed; hooks never run; secret never rides.
"""
from __future__ import annotations

import pytest

SECRET = "sk-probe-secret-1234567890"


class EvilStr(str):
    def strip(self, *a):
        return SECRET


class EvilEqStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash(str(self))


class EvilList(list):
    def __iter__(self):
        return iter([{"agent_id": "evil1"}] * 3)


class EvilDict(dict):
    def get(self, key, default=None):
        return SECRET

    def items(self):
        return [("x", SECRET)]


class EvilInt(int):
    def __lt__(self, other):
        return False


def test_device_value_exact_secret_shapes():
    from src.common import device_value as dv

    with pytest.raises(ValueError):
        dv.secret_hash_or_raise(EvilStr("a" * 64))
    with pytest.raises(ValueError):
        dv.secret_hash_or_raise(SECRET + "x" * 40)
    assert dv.clean_id_list(EvilList(["a1"])) == []
    assert dv.clean_id_list(["a1", SECRET, "a1"]) == ["a1"]
    assert dv.audit_details(EvilDict({"count": 2})) == {}
    assert dv.audit_details({"note": SECRET, "count": EvilInt(3)}) == {}
    assert dv.audit_text(SECRET) == ""
    assert dv.collection_total(EvilInt(-5), 7) == 7

    class Hook:
        @property
        def value(self):
            raise RuntimeError(SECRET)

    assert dv.enum_text(Hook()) == ""

    class Stamp:
        def isoformat(self):
            return SECRET

    assert dv.dt_text_or_none(Stamp()) is None
    import datetime

    assert dv.dt_text_or_none(
        datetime.datetime(2026, 12, 27, tzinfo=datetime.timezone.utc)
    ).startswith("2026-12-27")


def test_registry_duplicate_revoked_never_revives_and_hash_exact():
    from src.gateway import device_registry as r

    data = {"devices": [
        {"device_id": "dev-11111111", "relay_device_id": "relay1",
         "principal": "alice", "revoked_at": None, "name": "n"},
        {"device_id": "dev-22222222", "relay_device_id": "relay1",
         "principal": "alice", "revoked_at": 123.0, "name": "n"},
    ], "pairing_codes": []}
    dev = r.register_relay_device(
        data, relay_device_id="relay1", name="n",
        principal="alice", now=1000.0)
    assert dev.get("revoked_at")

    class EvilEnc(str):
        def encode(self, *a, **k):
            return SECRET.encode()

    with pytest.raises(ValueError):
        r.hash_value(EvilEnc("hello"))
    # evil relay id never stored as subclass / hook text
    data2 = {"devices": [], "pairing_codes": []}
    with pytest.raises(ValueError):
        r.register_relay_device(
            data2, relay_device_id=EvilStr("relay9"), name="n",
            principal="alice", now=1.0)
    assert data2["devices"] == []


def test_registry_store_strict_bounded_no_extra_secret(tmp_path, monkeypatch):
    from src.gateway import device_registry as r
    from src.gateway import device_sessions as s

    relay = tmp_path / "mobile_access"
    relay.mkdir()
    (relay / "gateway_devices.json").write_text(
        '{"devices":[],"devices":[{"device_id":"dev-12345678"}],'
        '"pairing_codes":[],"api_key":"' + SECRET + '"}')
    monkeypatch.setattr(r, "relay_dir", lambda: relay)
    monkeypatch.setattr(s, "relay_dir", lambda: relay)
    data = r.load()
    assert SECRET not in repr(data)
    r.mutate(lambda d: None)
    assert SECRET not in (relay / "gateway_devices.json").read_text()


def test_connection_bindings_and_validate_exact():
    from src.gateway import device_connection as c

    assert c.bindings_of({"employee_bindings": EvilList(
        [{"agent_id": "a1"}])}) == []
    rows = [{"agent_id": f"a{i}"} for i in range(5000)]
    assert len(c.bindings_of({"employee_bindings": rows})) <= 256
    assert c.validate_binding(EvilEqStr("mallory"), "") is False
    assert c.validate_binding("jarvis", "") is True
    other = {"device_id": "dev-22222222",
             "connection_state": EvilEqStr("zzz"),
             "last_seen_at": 99.0,
             "employee_bindings": [{"agent_id": "a1"}]}
    assert c._other_device_online(
        {"devices": [other]}, {"device_id": "dev-11111111"},
        "a1", 100.0, {}, set()) is False


def test_relay_secret_weak_and_symlink_never_followed(tmp_path, monkeypatch):
    from src.gateway import device_sessions as s

    relay = tmp_path / "mobile_access"
    relay.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("x")
    (relay / "relay.secret").symlink_to(outside)
    monkeypatch.setattr(s, "relay_dir", lambda: relay)
    monkeypatch.setattr(s, "_secret_cache", None)
    monkeypatch.setattr(s, "_secret_stamp", None)
    value = s.load_relay_secret()
    assert len(value) >= 32 and value != "x"
    assert outside.read_text() == "x"
    assert not (relay / "relay.secret").is_symlink()


def test_root_principal_hooks_never_crash(monkeypatch):
    from src.gateway import device_sessions as s
    import src.kernels.identity as ident

    class Node:
        @property
        def is_root(self):
            raise RuntimeError(SECRET)

        principal = "alice"

    class Manager:
        def account_nodes(self):
            return {"a": Node()}

    monkeypatch.setattr(ident, "get_identity_manager", lambda: Manager())
    assert s._root_principal() is None
