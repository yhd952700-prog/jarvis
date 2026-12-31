"""crypto-check 20261227: age/recovery/derive residual shapes fail-closed."""
import base64
import json

import pytest

from src.backup.age_crypto import (
    decrypt_age_bytes, encrypt_age_bytes, identity_from_seed, is_age_blob,
    recipient_of,
)
from src.backup.backup_manager import derive_backup_key
from src.backup.recovery_key import decrypt_recovery_key, import_recovery_key

IDENT = identity_from_seed(b"\x01" * 32)


def test_age_garbage_shapes_neutral_valueerror():
    for bad in (["x"], None, 123, {"k": "secret"}):
        with pytest.raises(ValueError):
            recipient_of(bad)
        with pytest.raises(ValueError):
            encrypt_age_bytes(b"hi", bad)
    for bad_plain in ("hello", ["x"], None, 123):
        with pytest.raises(ValueError):
            encrypt_age_bytes(bad_plain, IDENT)
    blob = encrypt_age_bytes(b"hi", IDENT)
    for bad_blob in ("LHAGE1x", ["x"], None):
        with pytest.raises(ValueError):
            decrypt_age_bytes(bad_blob, IDENT)
    assert is_age_blob(["LHAGE1"]) is False
    assert is_age_blob(None) is False
    assert is_age_blob(blob) is True
    for bad_seed in ("x" * 32, [1] * 32, None, b"\x01" * 31):
        with pytest.raises(ValueError):
            identity_from_seed(bad_seed)
    # bytearray seed is bytes-like, still works
    assert identity_from_seed(bytearray(b"\x01" * 32)) == IDENT
    assert decrypt_age_bytes(blob, IDENT) == b"hi"


def _recovery_body(**mut):
    key, salt = b"\x02" * 32, b"\x03" * 16
    iterations = mut.pop("_derive_iterations", 600_000)
    seed = derive_backup_key("password123", salt, iterations=iterations)
    payload = {
        "format": "jarvis-recovery-key-v1",
        "kdf": "pbkdf2-hmac-sha256",
        "iterations": iterations,
        "salt": base64.b64encode(salt).decode(),
        "blob": base64.b64encode(encrypt_age_bytes(key, identity_from_seed(seed))).decode(),
    }
    payload.update(mut)
    return base64.b64encode(json.dumps(payload).encode()).decode(), key


def test_recovery_tampered_header_rejected():
    body, key = _recovery_body()
    assert decrypt_recovery_key(body, "password123") == key
    # downgrade / coercion / kdf swap / extra fields / short salt all rejected
    for mut in (
        {"iterations": 1, "_derive_iterations": 1},
        {"iterations": "600000"},
        {"iterations": True},
        {"iterations": 600000.9},
        {"iterations": 10**9},
        {"kdf": "md5"},
        {"extra": {"secret": "x"}},
    ):
        bad, _ = _recovery_body(**mut)
        with pytest.raises(ValueError):
            decrypt_recovery_key(bad, "password123")
    # short salt (2 bytes) rejected even if blob matches
    salt = b"ab"
    seed = derive_backup_key("password123", salt, iterations=600_000)
    payload = {
        "format": "jarvis-recovery-key-v1", "kdf": "pbkdf2-hmac-sha256",
        "iterations": 600_000, "salt": base64.b64encode(salt).decode(),
        "blob": base64.b64encode(encrypt_age_bytes(key, identity_from_seed(seed))).decode(),
    }
    bad = base64.b64encode(json.dumps(payload).encode()).decode()
    with pytest.raises(ValueError):
        decrypt_recovery_key(bad, "password123")


def test_recovery_garbage_shapes():
    body, _ = _recovery_body()
    for bad_text in (["x"], None, 123, {"k": "secret"}):
        with pytest.raises(ValueError):
            decrypt_recovery_key(bad_text, "password123")
    for bad_pw in (["a"] * 8, b"password123", 12345678, None, "short"):
        with pytest.raises(ValueError):
            decrypt_recovery_key(body, bad_pw)
    # overwrite="false" must not overwrite: garbage flag rejected before write
    with pytest.raises(ValueError):
        import_recovery_key("/tmp", body, "password123", overwrite="false")


def test_derive_backup_key_shapes():
    ok = derive_backup_key("password123", b"\x03" * 16, iterations=1000)
    assert len(ok) == 32
    for pw, salt, it in (
        (["x"], b"\x03" * 16, 1000),
        (b"password123", b"\x03" * 16, 1000),
        ("password123", "salt", 1000),
        ("password123", b"", 1000),
        ("password123", b"\x03" * 16, True),
        ("password123", b"\x03" * 16, "1000"),
        ("password123", b"\x03" * 16, 0),
        ("password123", b"\x03" * 16, 10**9),
        ("", b"\x03" * 16, 1000),
    ):
        with pytest.raises(ValueError):
            derive_backup_key(pw, salt, iterations=it)
