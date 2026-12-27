"""vault-check 20261227: transit/find_env residual shapes fail-closed."""
from unittest.mock import MagicMock

import pytest

from src.security.vault_crypto import VaultTransitCrypto


def _crypto():
    c = object.__new__(VaultTransitCrypto)
    c._offline = False
    c._vault = MagicMock()
    return c


def test_verify_valid_flag_only_true():
    c = _crypto()
    t = c._vault._client.secrets.transit
    for bad in ("false", 1, ["true"], {"v": 1}):
        t.verify_hmac.return_value = {"data": {"valid": bad}}
        assert c.verify_hmac("k", "h", "d") is False
        t.verify_signed.return_value = {"data": {"valid": bad}}
        assert c.verify_rsa_pkcs1v15_sha256("k", "s", b"d") is False
    t.verify_hmac.return_value = {"data": {"valid": True}}
    assert c.verify_hmac("k", "h", "d") is True
    t.verify_hmac.return_value = ["garbage"]
    assert c.verify_hmac("k", "h", "d") is False


def test_transit_names_and_inputs_judged():
    c = _crypto()
    t = c._vault._client.secrets.transit
    assert c.hmac_sha256("../../etc", "d") is None
    assert c.hmac_sha256("k", ["d"]) is None
    assert c.encrypt("k", {"p": 1}) is None
    assert c.decrypt("k", ["ct"]) is None
    assert c.sign_rsa_pkcs1v15_sha256("k", "not-bytes") is None
    assert c.rotate_transit_key("../k") is False
    assert c.ensure_key("../../etc") is False
    assert c.ensure_key("k", key_type=["hmac"]) is False
    assert c.ensure_key("k", key_type="bogus") is False
    t.generate_hmac.assert_not_called()
    t.create_key.assert_not_called()


def test_transit_result_shapes_judged():
    c = _crypto()
    t = c._vault._client.secrets.transit
    t.generate_hmac.return_value = {"data": {"hmac": ["x"]}}
    assert c.hmac_sha256("k", "d") is None
    t.sign.return_value = {"data": {"signature": {"s": 1}}}
    assert c.sign_rsa_pkcs1v15_sha256("k", b"d") is None
    t.encrypt.return_value = {"data": {"ciphertext": ["ct"], "version": "x"}}
    assert c.encrypt("k", "p") is None
    t.encrypt.return_value = {"data": {"ciphertext": "vault:v1:ct",
                                       "version": "x"}}
    out = c.encrypt("k", "p")
    assert out == {"ciphertext": "vault:v1:ct", "key_name": "k",
                   "version": 1}
    t.decrypt.return_value = {"data": {"plaintext": ["x"]}}
    assert c.decrypt("k", "vault:v1:ct") is None


def test_hash_api_key_garbage():
    c = _crypto()
    c._offline = True
    with pytest.raises(ValueError):
        c.hash_api_key(["k"])
    with pytest.raises(ValueError):
        c.hash_api_key("")
    c2 = _crypto()
    t = c2._vault._client.secrets.transit
    t.generate_hmac.return_value = {"data": {"hmac": ["x"]}}
    assert c2.verify_api_key_hash("k", "h") is False


def test_find_env_names_judged(monkeypatch):
    from src.gateway import vault as v
    monkeypatch.setattr(v, "_get_store", lambda: object())
    monkeypatch.setattr(v, "vault_locked", lambda: False)
    monkeypatch.setattr(v, "_list_entries", lambda s: [
        {"id": "e1", "type": "env", "fields": {"name": "API_KEY"}}])
    assert v.find_env_entry_ids(["API_KEY"]) == {"API_KEY": "e1"}
    for bad in ("API_KEY", [["API_KEY"]], [""], [123], None, {"a": 1}):
        with pytest.raises(PermissionError):
            v.find_env_entry_ids(bad)
    with pytest.raises(PermissionError):
        v.find_env_entry_ids(["API_KEY"], space_id=["sp"])


def test_list_entries_garbage_names(monkeypatch):
    from src.gateway import vault as v

    class Store:
        def list(self):
            return [["x"], None, 123, "vault/entry/e1", "other"]
    monkeypatch.setattr(v, "_load_entry", lambda s, i: {
        "id": i, "created_at": "2026"})
    out = v._list_entries(Store())
    assert [e["id"] for e in out] == ["e1"]
