"""Vault next slice: rotation must be recoverable mid-failure, and a
crashed delete must not resurrect ownership onto a later secret."""
import json
import os

import pytest

from src.security.secret_store import (
    LocalEncryptedSecretStore,
    VaultSecretStore,
)


def test_rotate_mid_failure_still_readable_live_and_after_restart(tmp_path):
    d = str(tmp_path / "secrets")
    store = LocalEncryptedSecretStore(d, passphrase="old-pass")
    store.set("a", "x")
    store.set("b", "y")
    store.set("c", "z")
    real_set = store.set
    calls = {"n": 0}

    def flaky_set(name, value, ownership=None):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("simulated crash mid-rotation")
        return real_set(name, value)

    store.set = flaky_set
    with pytest.raises(OSError):
        store.rotate(new_passphrase="new-pass")
    store.set = real_set
    # Live store: every secret still readable (new DEK + prev fallback).
    assert store.get("a") == "x"
    assert store.get("b") == "y"
    assert store.get("c") == "z"
    # Restart with the NEW passphrase: still all readable.
    s2 = LocalEncryptedSecretStore(d, passphrase="new-pass")
    assert s2.get("a") == "x"
    assert s2.get("b") == "y"
    assert s2.get("c") == "z"
    # Retrying rotation completes and clears the prev-DEK window.
    s2.rotate(new_passphrase="third-pass")
    payload = json.loads((tmp_path / "secrets" / "master.kek").read_text())
    assert "prev_wrapped_deks" not in payload
    s3 = LocalEncryptedSecretStore(d, passphrase="third-pass")
    assert s3.get("a") == "x" and s3.get("b") == "y" and s3.get("c") == "z"


def test_orphan_ownership_not_inherited_by_new_secret(tmp_path):
    d = str(tmp_path / "secrets")
    store = LocalEncryptedSecretStore(d, passphrase="passphrase-1")
    store.set("k", "v1", ownership={"space_id": "space-a"})
    # Simulate crashed delete: value gone, ownership sidecar left behind.
    os.remove(store._secret_path("k"))
    store.set("k", "v2")  # PRESERVE on a non-existent secret
    view = store.get_ownership("k")
    assert view["scope"] == "global_legacy"
    assert store.get("k", space_id="space-b") == "v2"


class _FakeVaultClient:
    connected = True

    def __init__(self):
        self.data = {}
        self.fail_value_delete = False

    def read_secret(self, key):
        value = self.data.get(key)
        return {"value": value} if value is not None else None

    def write_secret(self, key, payload):
        self.data[key] = payload["value"]
        return True

    def delete_secret(self, key):
        if self.fail_value_delete and not key.endswith(".__ownership__"):
            return False
        return self.data.pop(key, None) is not None

    def list_secrets(self, prefix):
        return [k for k in self.data if k.startswith(prefix)]


def test_vault_delete_value_first_ownership_survives_failed_delete():
    client = _FakeVaultClient()
    store = VaultSecretStore(client)
    store.set("k", "v", ownership={"space_id": "space-a"})
    client.fail_value_delete = True
    assert store.delete("k") is False
    # Value still there AND still space-bound: never widened to legacy.
    assert store.get("k", space_id="space-b") is None
    assert store.get("k", space_id="space-a") == "v"
    client.fail_value_delete = False
    assert store.delete("k") is True
    assert store.get("k") is None
    # Orphan ownership (crashed delete) must not bind a later secret.
    store.set("k2", "v", ownership={"space_id": "space-a"})
    client.data.pop(store._p("k2"))
    store.set("k2", "v2")
    assert store.get_ownership("k2")["scope"] == "global_legacy"
