"""credential-check 20261226 guards: shape garbage fail-closed.

Scope: gateway CredentialFileStore + hash/verify/describe and the
connection-center in-memory vault residual surfaces (vault/sentinel/
key/oauth/token batches covered their own faces, not redone).
"""
import pytest

from src.gateway.auth import (
    CredentialFileStore, describe_credential, hash_credential,
    verify_credential,
)
from src.integrations.connection_center import InMemoryCredentialVault


def _store(tmp_path):
    return CredentialFileStore(str(tmp_path / "c.json"))


def test_hash_shape_garbage_rejected():
    for secret in (["pw"], {"pw": 1}, b"pw", "", None, 123):
        with pytest.raises(ValueError):
            hash_credential(secret, iterations=1000)
    for iterations in (True, "1000", 1000.5, 0, -1, 10 ** 12, None):
        with pytest.raises(ValueError):
            hash_credential("pw", iterations=iterations)
    for salt in ("abc", b"", b"x", ["a"], 123):
        with pytest.raises(ValueError):
            hash_credential("pw", iterations=1000, salt=salt)
    rec = hash_credential("pw", iterations=1000)
    assert verify_credential("pw", rec) is True
    assert verify_credential("nope", rec) is False


def test_verify_shape_garbage_and_huge_iterations_refused():
    rec = hash_credential("pw", iterations=1000)
    assert verify_credential(["pw"], rec) is False
    assert verify_credential("pw", {**rec, "iterations": "1000"}) is False
    assert verify_credential("pw", {**rec, "iterations": True}) is False
    # Tampered/imported huge iteration count must refuse, not hang login.
    assert verify_credential("pw", {**rec, "iterations": 10 ** 12}) is False
    assert verify_credential("pw", {**rec, "salt": ["x"]}) is False
    assert verify_credential("pw", {**rec, "hash": {"x": 1}}) is False
    assert verify_credential("pw", {**rec, "hash": rec["hash"][:8]}) is False


def test_describe_garbage_not_riding_out():
    out = describe_credential({"algo": ["x"], "iterations": {"a": 1}})
    assert out["configured"] is True
    assert out["algo"] is None
    assert out["iterations"] is None
    rec = hash_credential("pw", iterations=1000)
    out = describe_credential(rec)
    assert out["algo"] == "pbkdf2_hmac_sha256"
    assert out["iterations"] == 1000
    assert "salt" not in out and "hash" not in out


def test_store_principal_and_secret_shapes(tmp_path):
    s = _store(tmp_path)
    assert s.set_credential(["alice"], "pw", iterations=1000) is False
    assert s.set_credential("a\nb", "pw", iterations=1000) is False
    assert s.set_credential("bob", ["pw"], iterations=1000) is False
    assert s.set_credential("carol", "pw", iterations=True) is False
    assert s.load() == {}
    assert s.set_credential(" dave ", "pw", iterations=1000) is True
    assert list(s.load()) == ["dave"]
    assert s.credential_for(["dave"]) is None
    assert s.credential_for(" dave ") is not None
    assert s.remove_credential(["dave"]) is False
    assert s.remove_credential(" dave ") is True
    assert s.load() == {}


def test_export_import_shapes(tmp_path):
    s = _store(tmp_path)
    rec = hash_credential("pw", iterations=1000)
    assert s.import_credentials([("x", rec)]) == 0
    assert s.import_credentials("nope") == 0
    assert s.import_credentials({"": rec, "a\nb": rec}) == 0
    assert s.import_credentials({("a", "b"): rec}) == 0
    # Plaintext/sensitive extras never land in the credential file.
    assert s.import_credentials({"eve": {**rec, "password": "plain",
                                         "nested": {"token": "sekrit"}}}) == 1
    stored = s.load()["eve"]
    assert "password" not in stored
    assert "token" not in stored.get("nested", {})
    assert verify_credential("pw", stored) is True
    assert s.import_credentials({" frank ": rec}) == 1
    assert "frank" in s.load() and " frank " not in s.load()
    # Bare string is one principal, never iterated per character.
    assert list(s.export_credentials(principals="frank")) == ["frank"]
    assert list(s.export_credentials(principals=[["frank"], "eve"])) == ["eve"]
    assert s.export_credentials(principals=123) == {}


def test_memory_vault_shapes():
    v = InMemoryCredentialVault()
    with pytest.raises(ValueError):
        v.set(["x"], "v")
    with pytest.raises(ValueError):
        v.set("k", ["sekrit"])
    with pytest.raises(ValueError):
        v.set("a\nb", "v")
    v.set("k", "sekrit")
    assert v.get("k") == "sekrit"
    assert v.get(["k"]) is None
    assert v.delete(["k"]) is False
    assert v.delete("k") is True
