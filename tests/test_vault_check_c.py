"""vault-check-c: residual vault shapes fail-closed (20261226)."""
import json
import pytest
from fastapi import HTTPException

from src.ai.vault_runtime import parse_vault_refs, scrub_secrets
from src.common import os_keyring
from src.gateway import vault as gv


class _Store:
    def __init__(self, data=None, boom=False):
        self.data = data or {}
        self.boom = boom
    def get(self, k):
        if self.boom:
            raise RuntimeError("backend down")
        return self.data.get(k)
    def list(self):
        return list(self.data)


def test_lock_read_failure_and_garbage_fail_closed(monkeypatch):
    monkeypatch.setattr(gv, "_get_store", lambda: _Store(boom=True))
    assert gv.vault_locked() is True
    for raw in ("true", "yes", 1, True, ["1"], {"locked": True}):
        monkeypatch.setattr(gv, "_get_store",
                            lambda raw=raw: _Store({"vault/lock": raw}))
        assert gv.vault_locked() is True, raw
    for raw in (None, "", "0"):
        monkeypatch.setattr(gv, "_get_store",
                            lambda raw=raw: _Store({"vault/lock": raw}))
        assert gv.vault_locked() is False, raw


def test_garbage_ownership_never_global_visible():
    for bad in (False, 0, ["s1"], {"id": "s1"}, " s1\nx"):
        entry = {"space_id": bad}
        assert gv._visible_to_space(entry, "s1") is False, bad
        assert gv._entry_space_denied(entry, "s1") is True, bad
    assert gv._visible_to_space({}, "s1") is True  # legacy
    assert gv._visible_to_space({"space_id": "s1"}, "s1") is True
    assert gv._entry_space_denied({"space_id": "s1"}, "s1") is False


def test_corrupt_entry_fields_and_ownership_rejected():
    base = {"id": "e1", "type": "login", "label": "x",
            "fields": {"username": "u", "password": "p"},
            "created_at": "t", "updated_at": "t"}
    for mutate in (
        lambda e: e["fields"].update(password=["p"]),
        lambda e: e["fields"].update(token="ride"),
        lambda e: e.update(space_id=["s1"]),
        lambda e: e.update(label="x" * 5000),
    ):
        entry = json.loads(json.dumps(base)); mutate(entry)
        store = _Store({"vault/entry/e1": json.dumps(entry)})
        with pytest.raises(HTTPException) as ei:
            gv._load_entry(store, "e1")
        assert ei.value.detail["code"] == "vault_entry_corrupt"
    ok = _Store({"vault/entry/e1": json.dumps(base)})
    assert gv._load_entry(ok, "e1")["id"] == "e1"


def test_canonical_import_and_strength_shapes():
    assert gv.canonical_type(["login"]) == ""
    assert gv.canonical_type(" payment ") == "card"
    with pytest.raises(HTTPException):
        gv._normalize_import_item({"type": ["login"], "label": "x",
                                   "fields": {"username": "u", "password": "p"}})
    with pytest.raises(HTTPException):
        gv._normalize_import_item({"type": "login", "label": ["x"],
                                   "fields": {"username": "u", "password": "p"}})
    assert gv.password_strength(["x"])["score"] == 0
    assert gv.password_strength(None)["length"] == 0


def test_parse_refs_container_repr_refused():
    for ref in ({"entry_id": ["e1"], "field": "password", "inject_as": "pw"},
                {"entry_id": "e1", "field": {"a": 1}, "inject_as": "pw"},
                {"entry_id": "e1\nx", "field": "password", "inject_as": "pw"},
                {"entry_id": "e1", "field": "pass word", "inject_as": "pw"}):
        with pytest.raises(ValueError):
            parse_vault_refs({"vault_ref": ref})
    ok = parse_vault_refs({"vault_ref": {"entry_id": "e1",
                                         "field": "password",
                                         "inject_as": "pw"}})
    assert ok[0]["entry_id"] == "e1"


def test_scrub_keys_bytes_sets_and_garbage_needles():
    assert scrub_secrets({"secret123": "secret123"}, ["secret123"]) == \
        {"••••••••": "••••••••"}
    assert scrub_secrets(b"pw=secret123", ["secret123"]) == "pw=••••••••".encode()
    assert scrub_secrets({"secret123"}, ["secret123"]) == {"••••••••"}
    assert scrub_secrets("x", [123, None, ""]) == "x"
    cyc = {}; cyc["self"] = cyc; cyc["v"] = "secret123"
    out = scrub_secrets(cyc, ["secret123"])
    assert out["v"] == "••••••••" and out["self"] == "••••••••"


def test_os_keyring_garbage_shapes(monkeypatch):
    class Backend:
        priority = float("nan")
        name = "sk-secret123\ninjected"
        def get_password(self, s, u): return 12345
        def set_password(self, s, u, v): pass
        def delete_password(self, s, u): pass
    # priority NaN / garbage must not count as available
    import sys, types
    fake = types.ModuleType("keyring")
    fake.get_keyring = lambda: Backend()
    monkeypatch.setitem(sys.modules, "keyring", fake)
    monkeypatch.delenv("JARVIS_OS_KEYRING", raising=False)
    assert os_keyring._backend() is None
    Backend.priority = "banana"
    assert os_keyring._backend() is None
    Backend.priority = 5
    status = os_keyring.os_keyring_status()
    assert "secret123" not in json.dumps(status)
    assert "\n" not in (status["backend"] or "")
    assert os_keyring.load_kek(["/tmp"]) is None
    assert os_keyring.store_kek("/tmp/x", "a" * 32) is False
    assert os_keyring.store_kek(["/tmp"], b"a" * 32) is False
    assert os_keyring.delete_kek(["/tmp"]) is False
    # non-str stored entry is corrupt, not a KEK
    assert os_keyring.load_kek("/tmp/x") is None
