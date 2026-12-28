"""Vault sweep2: stale-instance writes after rotation, Vault ownership
read-failure widening, relative list keys, ownership-suffix collision,
Transit verify valid flag + base64 inputs, bind-before-value ordering."""
import base64
import threading

import pytest

from src.security.secret_store import (
    LocalEncryptedSecretStore,
    SecretBackendUnavailable,
    VaultSecretStore,
)
from src.security.vault_crypto import VaultTransitCrypto


def test_stale_instance_cannot_write_after_passphrase_rotation(tmp_path):
    d = str(tmp_path / "secrets")
    a = LocalEncryptedSecretStore(d, passphrase="old-pass")
    a.set("k", "v1")
    stale = LocalEncryptedSecretStore(d, passphrase="old-pass")
    a.rotate(new_passphrase="new-pass")
    # Stale instance still holds old passphrase/DEK: writing would land
    # ciphertext the rotated store cannot read. Must fail closed.
    with pytest.raises(SecretBackendUnavailable):
        stale.set("k2", "v2")
    fresh = LocalEncryptedSecretStore(d, passphrase="new-pass")
    assert fresh.get("k") == "v1"
    assert fresh.get("k2") is None
    with pytest.raises(SecretBackendUnavailable):
        stale.get("k")


def test_same_passphrase_rotation_stale_instance_refreshes(tmp_path):
    d = str(tmp_path / "secrets")
    a = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    a.set("k", "v1")
    stale = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    a.rotate(new_passphrase="passphrase-1")  # DEK rotates, passphrase same
    stale.set("k2", "v2")  # must refresh DEK, not write under old DEK
    fresh = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    assert fresh.get("k2") == "v2"
    assert stale.get("k") == "v1"


def test_concurrent_set_during_rotate_not_lost(tmp_path):
    d = str(tmp_path / "secrets")
    a = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    for i in range(5):
        a.set(f"k{i}", f"v{i}")
    b = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    errors = []

    def writer():
        try:
            b.set("k0", "updated")
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    t = threading.Thread(target=writer)
    a.rotate(new_passphrase="passphrase-1")
    t.start()
    t.join(timeout=30)
    assert not errors
    fresh = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    assert fresh.get("k0") == "updated"


class _FakeVaultClient:
    connected = True

    def __init__(self):
        self.data = {}
        self.fail_reads = False
        self.relative_list = False

    def read_secret(self, key):
        if self.fail_reads:
            raise RuntimeError("vault unreachable")
        value = self.data.get(key)
        return {"value": value} if value is not None else None

    def write_secret(self, key, payload):
        self.data[key] = payload["value"]
        return True

    def delete_secret(self, key):
        return self.data.pop(key, None) is not None

    def list_secrets(self, prefix):
        keys = [k for k in self.data if k.startswith(prefix)]
        if self.relative_list:  # real KV LIST returns keys relative to prefix
            return [k[len(prefix):] for k in keys]
        return keys


def test_vault_ownership_read_failure_does_not_widen():
    client = _FakeVaultClient()
    store = VaultSecretStore(client)
    store.set("k", "v", ownership={"space_id": "space-a"})
    client.fail_reads = True
    # Ownership unreadable: must not fall back to legacy-global visibility.
    assert store.get("k", space_id="space-b") is None
    ownership = store.get_ownership("k")
    assert ownership["scope"] == "corrupt"
    assert ownership["isolated"] is True


def test_vault_list_relative_keys():
    client = _FakeVaultClient()
    client.relative_list = True
    store = VaultSecretStore(client)
    store.set("alpha", "1")
    store.set("beta", "2", ownership={"space_id": "space-a"})
    assert sorted(store.list()) == ["alpha", "beta"]
    assert store.list(space_id="space-b") == ["alpha"]


def test_vault_ownership_suffix_name_rejected():
    client = _FakeVaultClient()
    store = VaultSecretStore(client)
    with pytest.raises(ValueError):
        store.set("k.__ownership__", "evil")
    with pytest.raises(ValueError):
        store.get("k.__ownership__")
    with pytest.raises(ValueError):
        store.delete("k.__ownership__")


def test_local_bind_ownership_before_value(tmp_path, monkeypatch):
    d = str(tmp_path / "secrets")
    store = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    store.set("k", "v1")  # legacy global
    real_write = store._write_ownership
    seen = {}

    def spy(name, ownership):
        # At ownership-write time the value must still be the old one:
        # narrowing happens before the new value becomes visible.
        seen["value_at_bind"] = store.get(name)
        return real_write(name, ownership)

    monkeypatch.setattr(store, "_write_ownership", spy)
    store.set("k", "v2", ownership={"space_id": "space-a"})
    assert seen["value_at_bind"] == "v1"
    assert store.get("k", space_id="space-b") is None
    assert store.get("k", space_id="space-a") == "v2"


class _FakeTransit:
    def __init__(self):
        self.calls = {}

    def generate_hmac(self, name, hash_input):
        self.calls["hmac_input"] = hash_input
        return {"data": {"hmac": "vault:v1:abc"}}

    def verify_hmac(self, name, hmac, input):
        self.calls["verify_hmac_input"] = input
        return {"data": {"valid": False}}

    def verify_signed(self, name, input_data, signature, hash_algorithm,
                      signature_algorithm):
        return {"data": {"valid": False}}

    def encrypt(self, name, plaintext):
        self.calls["encrypt_plaintext"] = plaintext
        return {"data": {"ciphertext": "vault:v1:xyz", "version": 1}}


def _crypto_with_transit(transit):
    crypto = object.__new__(VaultTransitCrypto)
    crypto._offline = False

    class _Vault:
        connected = True

        class _Client:
            class secrets:
                pass
        _client = _Client()
    _Vault._client.secrets.transit = transit
    crypto._vault = _Vault()
    return crypto


def test_transit_verify_respects_valid_flag():
    crypto = _crypto_with_transit(_FakeTransit())
    assert crypto.verify_hmac("k", "vault:v1:bad", "data") is False
    assert crypto.verify_rsa_pkcs1v15_sha256("k", "sig", b"data") is False


def test_transit_inputs_base64_encoded():
    transit = _FakeTransit()
    crypto = _crypto_with_transit(transit)
    crypto.hmac_sha256("k", "hello world!")
    assert transit.calls["hmac_input"] == base64.b64encode(
        b"hello world!").decode()
    crypto.encrypt("k", "hello world!")
    assert transit.calls["encrypt_plaintext"] == base64.b64encode(
        b"hello world!").decode()


def test_vault_client_read_error_not_absent():
    from src.integrations.vault.client import VaultClient, VaultConfig
    VaultClient.reset_instance()
    try:
        client = VaultClient.get_instance(VaultConfig())
        client._connected = True

        class _KV:
            def read_secret_version(self, path, mount_point):
                raise RuntimeError("connection refused")

            def list_secrets(self, path, mount_point):
                raise RuntimeError("connection refused")

        class _Secrets:
            kv = type("kv", (), {"v2": _KV()})()

        client._client = type("C", (), {"secrets": _Secrets()})()
        # Backend error must not masquerade as "secret absent" (that
        # widens space-owned secrets to legacy-global upstream).
        with pytest.raises(SecretBackendUnavailable):
            client.read_secret("liuhao/secrets/k.__ownership__")
        with pytest.raises(SecretBackendUnavailable):
            client.list_secrets("liuhao/secrets/")
    finally:
        VaultClient.reset_instance()
