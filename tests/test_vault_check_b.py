"""vault-check-b guards (20261226): shape/false-flag/traversal/fake-success."""
import pytest
from src.integrations.vault.secret_manager import SecretManager
from src.integrations.vault.client import VaultConfig
from src.security.vault_posture import vault_posture


class C:
    def __init__(s, ok=True):
        s.d = {}; s.ok = ok
    def write_secret(s, p, data):
        if s.ok: s.d[p] = data
        return s.ok
    def read_secret(s, p): return s.d.get(p)
    def list_secrets(s, p): return ["k1", 123, "../x"]
    def encrypt(s, k, t): return "enc:" + t
    def decrypt(s, k, t): return t[4:]


def test_traversal_and_shape_refused():
    c = C(); m = SecretManager(c)
    assert m.store_api_key("../../etc", "n", "k") is False
    assert m.store_api_key("k1", ["n"], "k") is False
    assert m.store_api_key("k1", "n", 123) is False
    assert m.store_provider_credential("../p", "m", {"a": 1}) is False
    assert c.d == {}


def test_verify_and_rotate_garbage():
    c = C(); m = SecretManager(c)
    c.d["api-keys/k1"] = {"api_key": "old", "key_hash": 123,
                          "rotation_count": "x", "created_at": "2020-01-01"}
    assert m.verify_api_key("k1", 123) is False
    assert m.verify_api_key("k1", "old") is False
    assert m.check_rotation_needed("k1", "x") is True
    new = m.rotate_api_key("k1")
    assert new and c.d["api-keys/k1"]["rotation_count"] == 1


def test_rotate_write_failure_not_fake_success():
    c = C(ok=False); m = SecretManager(c)
    c.d["api-keys/k1"] = {"api_key": "old", "rotation_count": 0}
    assert m.rotate_api_key("k1") == ""


def test_provider_roundtrip_json():
    c = C(); m = SecretManager(c)
    assert m.store_provider_credential("p", "m/x", {"a": "b"}) is True
    assert m.retrieve_provider_credential("p", "m/x") == {"a": "b"}
    c.d["providers/p/bad"] = {"encrypted_credentials_ref": "enc:not-json",
                              "key_name": "k"}
    assert m.retrieve_provider_credential("p", "bad") is None


def test_rotate_due_no_key_leak():
    c = C(); m = SecretManager(c)
    c.d["api-keys/k1"] = {"api_key": "old", "rotation_count": 0,
                          "created_at": "2020-01-01"}
    out = m.rotate_due_keys()
    assert out == {"k1": "rotated"}
    assert "sk-liu" not in str(out)


def test_posture_garbage_rows_and_false_flags():
    class S:
        backend_name = ["x"]; is_production_safe = "false"
        def list_metadata(s, space_id=None):
            return [{"name": ["n"], "ownership": "x"}, "bad",
                    {"name": "a", "ownership": {"isolated": "false",
                                                "scope": ["s"]}}]
        def health(s): return "false"
    r = vault_posture(S())
    assert r["health"] is False and r["production_safe"] is False
    assert r["backend"] == "unknown"
    assert r["summary"] == {"entries": 1, "space_isolated": 0,
                            "global_legacy": 1}
    assert r["entries"] == [{"name": "a", "scope": None, "isolated": False}]


def test_config_tls_and_kv_judged():
    assert VaultConfig(skip_tls_verify="false").skip_tls_verify is False
    assert VaultConfig(skip_tls_verify=True).skip_tls_verify is True
    with pytest.raises(ValueError):
        VaultConfig(kv_version="x")
    with pytest.raises(ValueError):
        VaultConfig(addr="http://vault.example.com:8200")
    with pytest.raises(ValueError):
        VaultConfig(mount="../secret")
