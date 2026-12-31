"""secret-check-c guards: residual secret shapes fail closed."""
import json
import os
from pathlib import Path

import pytest

from src.common.secret_value import (
    secret_env_flag, secret_kdf, secret_name, secret_passphrase,
    secret_path, secret_space_key, secret_value,
)
from src.security import secret_store as ss
from src.security.secret_store import (
    InMemorySecretStore, LocalEncryptedSecretStore, VaultSecretStore,
    normalize_ownership, ownership_view, ownership_visible_to,
    require_secret_backend,
)

FAKE = "FAKESECRET123"


class EvilStr(str):
    def strip(self, *a):
        return FAKE

    def encode(self, *a, **k):
        return FAKE.encode()

    def endswith(self, *a):
        return False


class EvilEq(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def test_exact_text_shapes():
    assert secret_name(EvilStr("ok")) is None
    assert secret_value(EvilStr("v")) is None
    assert secret_space_key(EvilStr("s1")) is None
    assert secret_passphrase(EvilStr("long-passphrase")) is None
    assert secret_kdf(EvilEq("banana")) is None
    assert secret_kdf("argon2") == "argon2"
    assert secret_name("a\ud800b") is None
    assert secret_value("a\ud800b") is None
    assert secret_passphrase("password\ud800") is None
    assert secret_name("good-name") == "good-name"
    assert secret_value("good") == "good"

    class EvilPath(os.PathLike):
        def __fspath__(self):
            return "/tmp/evil-redirect"

    assert secret_path(EvilPath()) is None
    assert secret_path(Path("/tmp/ok")) == "/tmp/ok"
    assert secret_path("/tmp/ok") == "/tmp/ok"
    # ownership: evil strip must not become the binding identity
    with pytest.raises(ValueError):
        normalize_ownership({"space_id": EvilStr("s1")})
    with pytest.raises(ValueError):
        normalize_ownership({EvilStr("space_id"): "s1"})
    assert normalize_ownership({"space_id": " s1 "}) == {"space_id": "s1"}
    # garbage ownership never reads legacy-global / visible
    assert ownership_view(["garbage"])["scope"] == "corrupt"
    assert ownership_visible_to(["garbage"], "s1") is False
    assert ownership_view({})["scope"] == "global_legacy"


def test_dev_ephemeral_false_string_never_plaintext(monkeypatch, tmp_path):
    assert secret_env_flag("false") is False
    assert secret_env_flag("0") is False
    assert secret_env_flag("off") is False
    assert secret_env_flag("banana") is False
    assert secret_env_flag(None) is False
    assert secret_env_flag("1") is True
    assert secret_env_flag(" true ") is True
    monkeypatch.setenv("JARVIS_SECRET_DEV_EPHEMERAL", "false")
    monkeypatch.delenv("JARVIS_SECRET_MASTER_PASSPHRASE", raising=False)
    monkeypatch.delenv("JARVIS_SECRET_KEY_FILE", raising=False)
    monkeypatch.setenv("JARVIS_SECRET_STORE_DIR", str(tmp_path / "store"))
    monkeypatch.setattr(ss, "_vault_reachable", lambda: False)
    store = require_secret_backend()
    assert not isinstance(store, InMemorySecretStore)


def test_tree_digest_refuses_symlink_escape(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text(FAKE)
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    (legacy / "a.bin").write_text("x")
    os.symlink(outside, legacy / "link.bin")
    with pytest.raises(OSError):
        ss._tree_digest(legacy)
    # clean tree still digests
    (legacy / "link.bin").unlink()
    assert set(ss._tree_digest(legacy)) == {"a.bin"}


def test_local_ownership_and_blob_strict_bounded(tmp_path):
    store = LocalEncryptedSecretStore(
        str(tmp_path / "store"), passphrase="long-passphrase-1",
        kdf="pbkdf2")
    store.set("k1", "v1", ownership={"space_id": "s1"})
    meta = Path(store._ownership_path("k1"))
    # duplicate keys must not widen space-owned to legacy-global
    meta.write_text(
        '{"version":1,"ownership":{"space_id":"s1"},"ownership":null}')
    assert store.get_ownership("k1")["scope"] == "corrupt"
    assert store.get("k1", space_id="other") is None
    # unbounded ownership file reads corrupt, not legacy
    meta.write_text('{"version":1,"ownership":{"space_id":"s1"},'
                    '"pad":"' + "x" * 200000 + '"}')
    assert store.get_ownership("k1")["scope"] == "corrupt"
    # duplicate-key blob refused neutrally
    store.set("k2", "v2")
    blob_path = Path(store._secret_path("k2"))
    blob = json.loads(blob_path.read_text())
    blob_path.write_text(
        '{"nonce":"%s","nonce":"%s","ct":"%s"}'
        % (blob["nonce"], blob["nonce"], blob["ct"]))
    with pytest.raises(ss.SecretBackendUnavailable):
        store.get("k2")


def test_vault_list_bounded_and_exceptions_neutral():
    class Client:
        connected = True

        def list_secrets(self, prefix):
            return [f"k{i}" for i in range(20000)]

        def read_secret(self, path):
            raise RuntimeError(f"boom api_key={FAKE}")

        def write_secret(self, path, data):
            raise RuntimeError(f"boom api_key={FAKE}")

        def delete_secret(self, path):
            raise RuntimeError(f"boom api_key={FAKE}")

    vs = VaultSecretStore(Client())
    assert len(vs.list()) <= 10000
    assert vs.get("k1") is None
    assert vs.delete("k1") is False
    with pytest.raises(ss.SecretBackendUnavailable) as exc:
        vs.set("k1", "v1")
    assert FAKE not in str(exc.value)

    class BadHealth:
        @property
        def connected(self):
            raise RuntimeError(f"boom {FAKE}")

    vs2 = VaultSecretStore.__new__(VaultSecretStore)
    vs2._client = BadHealth()
    assert vs2.health() is False
    with pytest.raises(ss.SecretBackendUnavailable):
        VaultSecretStore(BadHealth())


def test_derive_kek_garbage_never_downgrades():
    salt = b"1234567890123456"
    with pytest.raises(Exception):
        ss._derive_kek("pw", salt, "banana", pbkdf2_iterations=1)
    with pytest.raises(Exception):
        ss._derive_kek(EvilStr("pw"), salt, "pbkdf2", pbkdf2_iterations=1)
    with pytest.raises(Exception):
        ss._derive_kek("pw", "not-bytes", "pbkdf2", pbkdf2_iterations=1)
    with pytest.raises(Exception):
        ss._derive_kek("pw", salt, "pbkdf2", pbkdf2_iterations=0)
    with pytest.raises(Exception):
        ss._derive_kek("pw", salt, "pbkdf2",
                       pbkdf2_iterations=10 ** 9)
    assert len(ss._derive_kek(
        "pw", salt, "pbkdf2", pbkdf2_iterations=1000)) == 32
