import json
from pathlib import Path
import pytest
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore, VaultSecretStore,
    SecretBackendUnavailable)
from src.security.app_env_secrets import ensure_secret_key

def test_local_ctor_garbage(tmp_path):
    for kw in ({"passphrase": {"api_key": "LEAK"}},
               {"passphrase": "x"},
               {"key_file": {"api_key": "LEAK"}},
               {"kdf": "md5-weak", "passphrase": "long-enough-pass"},
               {"create": "false"}):
        with pytest.raises(Exception) as ei:
            LocalEncryptedSecretStore(str(tmp_path / "s"), **kw)
        assert "LEAK" not in str(ei.value)
    with pytest.raises(Exception):
        LocalEncryptedSecretStore({"api_key": "LEAK"})

def test_local_rotate_and_master_garbage(tmp_path):
    d = str(tmp_path / "s")
    s = LocalEncryptedSecretStore(d, passphrase="long-enough-pass", kdf="pbkdf2")
    s.set("a", "v1")
    for kw in ({"new_passphrase": "x"},
               {"new_passphrase": {"api_key": "LEAK"}},
               {"new_key_file": {"api_key": "LEAK"}}):
        with pytest.raises(Exception) as ei:
            s.rotate(**kw)
        assert "LEAK" not in str(ei.value)
    assert s.get("a") == "v1"
    p = Path(d) / "master.kek"
    payload = json.loads(p.read_text())
    for mutate in ({"kek_kind": "garbage"}, {"version": 999},
                   {"kdf": "md5-weak"},
                   {"prev_wrapped_deks": ["AAAA"] * 100}):
        bad = dict(payload); bad.update(mutate); p.write_text(json.dumps(bad))
        with pytest.raises(SecretBackendUnavailable):
            LocalEncryptedSecretStore(d, passphrase="long-enough-pass", kdf="pbkdf2")
    p.write_text(json.dumps(payload) + " " * 2_000_000)
    with pytest.raises(SecretBackendUnavailable):
        LocalEncryptedSecretStore(d, passphrase="long-enough-pass", kdf="pbkdf2")

def test_inmemory_tampered_rows():
    m = InMemorySecretStore(); m.set("a", "v")
    m._store["b"] = {"api_key": "LEAK"}; m._store[123] = "x"
    m._store["c\nd"] = "y"
    assert m.list() == ["a"]
    assert m.get("b") is None

class _Client:
    connected = True
    def __init__(self): self.d = {}
    def read_secret(self, k): return self.d.get(k)
    def write_secret(self, k, v): self.d[k] = v; return "false"
    def delete_secret(self, k): return "false"
    def list_secrets(self, p):
        return ["ok", "bad\nname", "ok", 123, ""]

def test_vault_fake_success_and_list():
    c = _Client(); v = VaultSecretStore(c)
    with pytest.raises(SecretBackendUnavailable):
        v.set("a", "v")
    assert v.delete("a") is False
    assert v.list() == ["ok"]

def test_app_env_duplicate_and_huge(tmp_path):
    p = tmp_path / "app.env"
    p.write_text("SECRET_KEY=first-long-value\nSECRET_KEY=second-long-value\n")
    assert ensure_secret_key(p, environ={}) is None
    p.write_text("SECRET_KEY=" + "A" * 200000 + "\nOTHER=1\n")
    assert ensure_secret_key(p, environ={}) is None
    p.write_text("SECRET_KEY=abc\n")
    assert ensure_secret_key(p, environ={}) == "abc"
