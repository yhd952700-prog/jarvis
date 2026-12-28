"""vault-check-e 守卫：client/secret_manager/posture/crypto 残留形状。"""
from unittest.mock import MagicMock

from src.common.vault_value import vault_id, vault_lock_locked, vault_owner_space, vault_text
from src.integrations.vault.client import VaultClient, VaultConfig
from src.integrations.vault.secret_manager import SecretManager
from src.security.vault_crypto import VaultTransitCrypto
from src.security.vault_posture import vault_posture


class EvilStr(str):
    def strip(self):
        return "secret123"


class EvilEq:
    def __eq__(self, other):
        return True
    __hash__ = object.__hash__


def test_exact_types_and_lock_evil_eq():
    assert vault_text(EvilStr("x")) == ""
    assert vault_id(EvilStr("x")) == ""
    assert vault_lock_locked(EvilEq()) is True
    assert vault_owner_space(EvilEq()) is None
    assert vault_text("a\ud800b") == ""


def test_posture_bounded_backend_health_crash():
    class S:
        backend_name = "sk-secretvalue123456\ninjected"
        is_production_safe = True
        def list_metadata(self, space_id=None):
            return [{"name": "n%d" % i,
                     "ownership": {"scope": "s\nx", "isolated": True}}
                    for i in range(5000)]
        def health(self):
            raise RuntimeError("boom secret123")
    r = vault_posture(S())
    assert len(r["entries"]) <= 1000
    assert "secret" not in r["backend"] and "\n" not in r["backend"]
    assert r["entries"][0]["scope"] is None
    assert r["health"] is False


def _client():
    VaultClient.reset_instance()
    return VaultClient(VaultConfig(
        addr="https://vault.example.com", token="t",
        mount="secret", kv_version="2"))


def test_client_connected_tamper_and_response_shapes():
    c = _client()
    try:
        c._connected = "false"
        c._client = None
        assert c._enforce_usable_backend() is False
        c._connected = True
        mock = MagicMock()
        mock.secrets.transit.encrypt_data.return_value = {
            "data": {"ciphertext": ["secret123"]}}
        mock.secrets.kv.v2.list_secrets.return_value = {"data": {"keys": [
            "../evil", "ok", "folder/", "x" * 5000, 123,
            *["k%d" % i for i in range(5000)]]}}
        c._client = mock
        assert c.encrypt("key1", "hello") is None
        assert c.encrypt("key1", "A" * 2000000) is None
        keys = c.list_secrets("pre")
        assert len(keys) <= 1000 and "../evil" not in keys
        assert "ok" in keys and "folder/" in keys
        mock.secrets.transit.decrypt_data.return_value = {
            "data": {"plaintext": ["secret"]}}
        assert c.decrypt("key1", "ct") is None
    finally:
        VaultClient.reset_instance()


class FakeClient:
    def __init__(self):
        self.store = {}
    def write_secret(self, p, d):
        self.store[p] = d
        return True
    def read_secret(self, p):
        return self.store.get(p)
    def list_secrets(self, p):
        return ["a", "a", *["k%d" % i for i in range(5000)]]
    def encrypt(self, k, p):
        return "enc"
    def decrypt(self, k, c):
        return '{"a":1,"a":2,"x":NaN}'


def test_secret_manager_shapes():
    fc = FakeClient()
    sm = SecretManager(fc)
    fc.store["api-keys/k1"] = {"key_hash": "é" * 10,
                               "created_at": "2999-01-01T00:00:00"}
    assert sm.verify_api_key("k1", "provided") is False
    assert sm.check_rotation_needed("k1", 90) is True
    assert sm.store_provider_credential(
        "prov", "/".join(["m"] * 500), {"k": "v"}) is False
    fc.store["providers/prov/model"] = {
        "encrypted_credentials_ref": "enc", "key_name": "../../evil"}
    assert sm.retrieve_provider_credential("prov", "model") is None
    out = sm.rotate_due_keys()
    assert len(out) <= 1000


def test_crypto_fake_online_and_surrogate():
    class FakeVault:
        connected = "false"
        def connect(self):
            return True
    vc = VaultTransitCrypto(FakeVault())
    assert vc.is_online is False
    assert vc.verify_api_key_hash("k", "\ud800abc") is False

    class BadConn:
        @property
        def connected(self):
            raise RuntimeError("secret123")
        def connect(self):
            pass
    vc2 = VaultTransitCrypto(BadConn())
    assert vc2.is_online is False
