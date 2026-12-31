"""恢复钥匙：本地加密备份跨机恢复（Hughes 2026-12-21 批准口径）。

备份只放本地加密；恢复钥匙口令加密、机主手写保管。
"""
from __future__ import annotations

import pytest

from src.backup.auto_backup import _load_or_create_backup_key, load_backup_key
from src.backup.recovery_key import (
    decrypt_recovery_key,
    export_recovery_key,
    import_recovery_key,
)

PASS = "correct horse battery staple"


def test_export_import_roundtrip_new_machine(tmp_path):
    src = tmp_path / "old-machine"
    src.mkdir()
    key = _load_or_create_backup_key(src)
    text = export_recovery_key(src, PASS)
    assert "JARVIS RECOVERY KEY" in text
    assert key.hex() not in text  # 文本不含明文密钥

    dst = tmp_path / "new-machine"
    dst.mkdir()
    result = import_recovery_key(dst, text, PASS)
    assert result["status"] == "imported"
    assert load_backup_key(dst) == key
    # 幂等：同一把再导一次不报错
    assert import_recovery_key(dst, text, PASS)["status"] == "already_present"


def test_wrong_passphrase_fail_closed(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _load_or_create_backup_key(src)
    text = export_recovery_key(src, PASS)
    dst = tmp_path / "dst"
    dst.mkdir()
    with pytest.raises(ValueError):
        import_recovery_key(dst, text, "wrong passphrase here")
    assert not (dst / "backup.key").exists()  # 没写任何文件


def test_existing_different_key_not_overwritten(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _load_or_create_backup_key(src)
    text = export_recovery_key(src, PASS)
    dst = tmp_path / "dst"
    dst.mkdir()
    other = _load_or_create_backup_key(dst)
    with pytest.raises(ValueError):
        import_recovery_key(dst, text, PASS)
    assert load_backup_key(dst) == other  # 原密钥完好
    import_recovery_key(dst, text, PASS, overwrite=True)
    assert load_backup_key(dst) == decrypt_recovery_key(text, PASS)


def test_short_passphrase_and_garbage_text_rejected(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    _load_or_create_backup_key(src)
    with pytest.raises(ValueError):
        export_recovery_key(src, "short")
    with pytest.raises(ValueError):
        decrypt_recovery_key("not a recovery key", PASS)


def test_export_without_backup_key_fails(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ValueError):
        export_recovery_key(empty, PASS)
    assert not (empty / "backup.key").exists()  # 不新建空密钥
