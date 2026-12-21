"""age 备份加密（2026-12-20）：新写 age、旧 LHBAK 只读、演练对账。"""
import io
import os
from pathlib import Path

import pytest

from src.backup.age_crypto import (
    decrypt_age_bytes,
    encrypt_age_bytes,
    generate_identity,
    identity_from_seed,
    recipient_of,
)
from src.backup.auto_backup import (
    auto_backup_status,
    list_local_backups,
    run_daily_auto_backup,
    run_temp_restore_drill,
)
from src.backup.backup_manager import (
    decrypt_backup_bytes,
    encrypt_backup_bytes,
    encrypt_backup_stream,
)


def test_age_roundtrip_and_wrong_key():
    ident = generate_identity()
    assert recipient_of(ident).startswith("age1")
    blob = encrypt_age_bytes(b"secret payload", ident)
    assert blob.startswith(b"LHAGE1")
    assert decrypt_age_bytes(blob, ident) == b"secret payload"
    with pytest.raises(ValueError, match="钥匙不对"):
        decrypt_age_bytes(blob, generate_identity())


def test_seed_identity_stable_and_valid():
    seed = b"k" * 32
    ident = identity_from_seed(seed)
    assert ident == identity_from_seed(seed)
    assert ident.startswith("AGE-SECRET-KEY-1")
    assert recipient_of(ident).startswith("age1")
    with pytest.raises(ValueError):
        identity_from_seed(b"short")


def test_new_backup_bytes_are_age_not_lhbak():
    key = os.urandom(32)
    blob = encrypt_backup_bytes(b"hello", key)
    assert blob.startswith(b"LHAGE1")
    assert not blob.startswith(b"LHBAK")
    assert decrypt_backup_bytes(blob, key) == b"hello"
    with pytest.raises(ValueError, match="钥匙不对"):
        decrypt_backup_bytes(blob, os.urandom(32))
    with pytest.raises(ValueError):
        encrypt_backup_bytes(b"x", b"short")


def test_stream_multichunk_and_truncation_rejected():
    key = os.urandom(32)
    data = os.urandom(2_500_000)
    buf = io.BytesIO()
    encrypt_backup_stream(io.BytesIO(data), key, buf)
    blob = buf.getvalue()
    assert decrypt_backup_bytes(blob, key) == data
    with pytest.raises(ValueError):
        decrypt_backup_bytes(blob[:-100], key)
    with pytest.raises(ValueError):
        decrypt_backup_bytes(blob + blob, key)


def test_legacy_lhbak_readonly_decrypt():
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    key = os.urandom(32)
    nonce = os.urandom(12)
    legacy2 = b"LHBAK2" + nonce + AESGCM(key).encrypt(nonce, b"old2", b"LHBAK2")
    assert decrypt_backup_bytes(legacy2, key) == b"old2"
    nonce = os.urandom(12)
    legacy1 = b"LHBAK1" + nonce + AESGCM(key).encrypt(nonce, b"old1", None)
    assert decrypt_backup_bytes(legacy1, key) == b"old1"
    with pytest.raises(ValueError):
        decrypt_backup_bytes(legacy2, os.urandom(32))


def test_auto_backup_age_and_temp_restore_drill(tmp_path: Path):
    data = tmp_path / "data"
    (data / "config").mkdir(parents=True)
    (data / "data").mkdir()
    (data / "config" / "app.json").write_text('{"a": 1}', encoding="utf-8")
    (data / "data" / "note.txt").write_text("hello jarvis", encoding="utf-8")
    (data / "user.bin").write_bytes(os.urandom(4096))
    meta = run_daily_auto_backup(data, respect_resource_pressure=False)
    raw = Path(meta.file_path).read_bytes()
    assert raw.startswith(b"LHAGE1")
    assert meta.metadata.get("encryption_format") == "age"
    status = auto_backup_status(data)
    assert status["encryption_format"] == "age"
    listing = list_local_backups(data)
    assert listing["backups"][0]["encryption_format"] == "age"
    drill = run_temp_restore_drill(data)
    assert drill["ok"] is True, drill
    assert drill["restored_files"] == drill["disk_files"] > 0
    assert drill["restored_bytes"] == drill["disk_bytes"] > 0
    # 真实数据未被演练动过
    assert (data / "data" / "note.txt").read_text(encoding="utf-8") == "hello jarvis"


def test_drill_no_backup_honest(tmp_path: Path):
    drill = run_temp_restore_drill(tmp_path)
    assert drill["ok"] is False
    assert "没有可演练的备份" in drill["message"]
