"""secret-check 20261227 guards: secret-store residual shapes fail-closed.

Scope: InMemory/Local/Vault secret stores + ownership view/visibility +
app.env SECRET_KEY ensure. Credential/vault/token/redaction batches
covered their own faces, not redone.
"""
import pytest

from src.security.app_env_secrets import ensure_secret_key
from src.security.secret_store import (
    InMemorySecretStore, VaultSecretStore, normalize_ownership,
    ownership_view, ownership_visible_to,
)


def test_inmemory_name_value_garbage():
    s = InMemorySecretStore()
    for name in (["x"], "", "  ", "a\nb", "a\x00b", None, 123,
                 "x.__ownership__", "n" * 513):
        with pytest.raises(ValueError):
            s.set(name, "v")
    for value in (["secret"], {"s": 1}, b"v", "", None, 123):
        with pytest.raises(ValueError):
            s.set("a", value)
    assert s.list() == []
    s.set("a", "v")
    assert s.get("a") == "v"
    for name in (["a"], "", None, 123):
        assert s.get(name) is None
        assert s.delete(name) is False
    assert s.delete("a") is True


def test_ownership_garbage_fail_closed():
    with pytest.raises(ValueError):
        normalize_ownership({"space_id": "s", 1: "x", "z": "y"})
    view = ownership_view({"space_id": ["s"]})
    assert view["isolated"] is True and view["space_id"] is None
    assert ownership_visible_to({"space_id": ["s"]}, "s") is False
    assert ownership_visible_to({"space_id": "['s']"}, ["s"]) is False
    assert ownership_visible_to({"space_id": "True"}, True) is False
    assert ownership_visible_to({"space_id": "s1"}, "s1") is True
    assert ownership_visible_to({"space_id": "s1"}, "s2") is False
    assert ownership_visible_to(None, "") is True
    assert ownership_visible_to(None, ["s"]) is False


def test_ownership_name_garbage():
    s = InMemorySecretStore()
    s.set("a", "v", ownership={"space_id": "s1"})
    assert s.get("a", space_id="s1") == "v"
    assert s.get("a", space_id=["s1"]) is None
    with pytest.raises(ValueError):
        s.set_ownership(["a"], {"space_id": "s1"})
    assert s.get_ownership(["a"])["isolated"] is True


class _Client:
    connected = True

    def __init__(self):
        self.d = {}

    def read_secret(self, k):
        return self.d.get(k)

    def write_secret(self, k, v):
        self.d[k] = v
        return True

    def delete_secret(self, k):
        return self.d.pop(k, None) is not None

    def list_secrets(self, p):
        if p.endswith("dir/"):
            return []
        return [123, None, "ok", "x.__ownership__", "dir/"]


def test_vault_store_garbage():
    c = _Client()
    v = VaultSecretStore(c)
    for name, value in ((["a"], "v"), ("a\nb", "v"), ("a", ["s"]),
                        ("a", ""), ("a", None)):
        with pytest.raises(ValueError):
            v.set(name, value)
    assert c.d == {}
    v.set("ok", "v")
    c.d["liuhao/secrets/b"] = {"value": ["s"]}
    assert v.get("b") is None
    assert v.list() == ["ok"]
    c.connected = "false"
    assert v.health() is False
    with pytest.raises(Exception):
        VaultSecretStore(c)


def test_app_env_garbage(tmp_path):
    p = tmp_path / "app.env"
    p.write_text("SECRET_KEY=abc\n", encoding="utf-8")
    assert ensure_secret_key(["x"], environ={}) is None
    assert ensure_secret_key(p, environ=[]) is None
    env = {"SECRET_KEY": ["x"]}
    assert ensure_secret_key(p, environ=env) == "abc"
    assert env["SECRET_KEY"] == "abc"


def test_local_store_garbage(tmp_path):
    from src.security.secret_store import LocalEncryptedSecretStore
    s = LocalEncryptedSecretStore(str(tmp_path / "store"),
                                  passphrase="test-passphrase")
    for name, value in ((["a"], "v"), ("a\nb", "v"), ("a", ["s"]),
                        ("a", "")):
        with pytest.raises(ValueError):
            s.set(name, value)
    s.set("a", "v")
    assert s.get("a") == "v"
    assert s.get(["a"]) is None
    assert s.delete(["a"]) is False
    # Tampered blob: neutral error, no name/exc repr ride-along.
    import json
    from pathlib import Path
    blob = next(Path(tmp_path / "store").glob("*.bin"))
    blob.write_text(json.dumps({"nonce": ["x"], "ct": {"y": 1}}),
                    encoding="utf-8")
    with pytest.raises(Exception) as ei:
        s.get("a")
    assert "['x']" not in str(ei.value)
