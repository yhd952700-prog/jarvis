"""Model-config residual guards (config-check-b 20261226).

Registration: docs/CONFIG-CHECK-B-20261226.md
Catalog-check-b covered create/update write shapes; this covers
verified/default authority, backup import/export, credential
overwrite on failed writes, and stock/container read shapes.
"""
import sqlite3

import pytest

from src.ai.model_config import ModelConfigError, ModelConfigStore


class _Vault:
    def __init__(self):
        self.d = {}

    def set(self, k, v):
        self.d[k] = v

    def get(self, k):
        return self.d.get(k)

    def delete(self, k):
        self.d.pop(k, None)


def _store(tmp_path):
    vault = _Vault()
    store = ModelConfigStore(db_path=str(tmp_path / "mc.db"),
                             key_path=str(tmp_path / "mc.key"),
                             vault=vault)
    return store, vault


def _create(store, name="A", owner="alice", **over):
    payload = {"name": name, "provider": "deepseek", "model": "m1",
               "api_key": "sk-realkey123"}
    payload.update(over)
    return store.create(payload, "admin", owner_principal=owner)


def test_verified_only_real_true_and_default_visibility(tmp_path):
    s, _ = _store(tmp_path)
    a = _create(s)
    b = _create(s, name="B", owner="bob", api_key="sk-other123")
    for ok in ("false", "true", 1, ["yes"]):
        s.mark_verified(b["id"], ok)
        assert s.get_public(b["id"])["verified"] is False
    s.mark_verified(b["id"], True)
    assert s.get_public(b["id"])["verified"] is True
    # Restricted view must not crown someone else's model default.
    with pytest.raises(ModelConfigError):
        s.set_default(b["id"], "alice", visible_to=["alice"])
    assert s.get_public(a["id"])["is_default"] is True
    assert s.get_public(b["id"])["is_default"] is False


def test_disabled_first_is_not_default(tmp_path):
    s, _ = _store(tmp_path)
    c = s.create({"name": "C", "provider": "mock", "model": "m",
                  "enabled": False}, "admin")
    assert c["enabled"] is False and c["is_default"] is False


def test_backup_import_judged_and_export_owners(tmp_path):
    s, _ = _store(tmp_path)
    _create(s)
    _create(s, name="C", owner="a", provider="mock", api_key=None)
    # Bare string is ONE owner, never its characters.
    exported = s.export_encrypted_rows(owners="alice")
    assert [r["owner_principal"] for r in exported] == ["alice"]
    bad = {"id": "x1", "name": "X", "provider": "evil", "model": "m",
           "base_url": "javascript:alert(1)", "timeout": "banana",
           "is_default": "false", "enabled": "false",
           "created_at": "t", "updated_at": "t",
           "owner_principal": "alice", "approval_id": "leak"}
    assert s.import_encrypted_rows([bad]) == 0
    assert s.import_encrypted_rows("garbage") == 0
    good = dict(bad, provider="deepseek", base_url=None, timeout=30,
                is_default=0, enabled=1)
    assert s.import_encrypted_rows([good]) == 1
    row = s.get_public("x1")
    assert row["enabled"] is True and row["is_default"] is False
    assert row["timeout"] == 30.0


def test_masked_or_garbage_secret_never_overwrites(tmp_path):
    s, vault = _store(tmp_path)
    a = _create(s)
    for secret in ("****", "sk-a…mnop", "has space", ["x"], ""):
        assert s.import_plaintext_secrets({a["id"]: secret}) == 0
        assert vault.d[f"model/{a['id']}"] == "sk-realkey123"
    # Unknown id stores no orphan credential.
    assert s.import_plaintext_secrets({"nope": "sk-newkey123"}) == 0
    assert "model/nope" not in vault.d
    assert s.import_plaintext_secrets({a["id"]: "sk-newkey123"}) == 1
    assert vault.d[f"model/{a['id']}"] == "sk-newkey123"


def test_failed_writes_do_not_touch_credentials(tmp_path):
    s, vault = _store(tmp_path)
    _create(s)
    b = _create(s, name="B", owner="bob", api_key="sk-other123")
    before = dict(vault.d)
    with pytest.raises(ModelConfigError):
        s.create({"name": "A", "provider": "deepseek", "model": "m",
                  "api_key": "sk-orphan123"}, "admin")
    assert vault.d == before
    with pytest.raises(ModelConfigError):
        s.update(b["id"], {"name": "A", "api_key": "sk-newkey999"},
                 "admin")
    assert vault.d == before


def test_container_ids_and_stock_garbage_read_clean(tmp_path):
    s, _ = _store(tmp_path)
    a = _create(s)
    assert s.resolve(["x"]) is None
    with pytest.raises(ModelConfigError):
        s.get_public(["x"])
    with pytest.raises(ModelConfigError):
        s.delete(["x"], "admin")
    conn = sqlite3.connect(str(tmp_path / "mc.db"))
    conn.execute(
        "UPDATE ai_model_configs SET enabled='false',"
        "is_default='false',timeout='banana',"
        "base_url='javascript:alert(1)' WHERE id=?", (a["id"],))
    conn.commit()
    conn.close()
    row = s.get_public(a["id"])
    assert row["enabled"] is False and row["is_default"] is False
    assert row["timeout"] == 120.0 and row["base_url"] is None
    assert s.resolve(a["id"]) is None
