"""Wave 2 P0-8：会话库默认落用户数据目录 + 迁移/备份恢复演练。

验收：
- 全新启动后 conversation_store.db 落在用户数据目录，不在仓库根；
- 重启后历史仍在（同一默认路径读回）；
- 迁移保留原有数据：仓库根旧库一次性领养，行数一致；
- 备份恢复演练：旧库备份 md5/行数、迁移后行数、恢复后行数三方一致。
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sqlite3

import pytest

from src.ai import conversation_store as conv_module
from src.ai.conversation_store import ConversationStore, _default_db_path
from src.common.env_compat import platform_data_dir


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """隔离环境变量：JARVIS_DATA_DIR 指向临时目录，CONVERSATION_DB_PATH 清空。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("CONVERSATION_DB_PATH", raising=False)
    return tmp_path


def _md5(path) -> str:
    digest = hashlib.md5()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _row_count(path) -> int:
    conn = sqlite3.connect(path)
    try:
        return int(conn.execute("SELECT COUNT(*) FROM conversation_turns").fetchone()[0])
    finally:
        conn.close()


def test_default_path_is_user_data_dir(clean_env, tmp_path):
    """未显式设置时，默认路径在用户数据目录，不在仓库根。"""
    path = _default_db_path()
    assert path == str(tmp_path / "data" / "conversation_store.db"), path
    repo_root = str(conv_module._PROJECT_ROOT)
    assert not path.startswith(repo_root + os.sep), "默认路径不得在仓库根"


def test_explicit_overrides_win(monkeypatch, tmp_path):
    """显式路径优先级不变：CONVERSATION_DB_PATH > JARVIS_DATA_DIR。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "custom.db"))
    assert _default_db_path() == str(tmp_path / "custom.db")
    monkeypatch.delenv("CONVERSATION_DB_PATH")
    assert _default_db_path() == str(tmp_path / "data" / "conversation_store.db")


def test_legacy_repo_root_db_is_adopted(monkeypatch, tmp_path):
    """仓库根旧库一次性领养：行数一致，字节一致，旧文件留作备份。"""
    legacy_path = tmp_path / "conversation_store.db"
    legacy = ConversationStore(db_path=str(legacy_path))
    legacy.append_turn("jarvis-alice-s1", 1, "旧库第一句", "旧库第一答")
    legacy.append_turn("jarvis-alice-s1", 2, "旧库第二句", "旧库第二答")
    legacy_rows = 4
    assert _row_count(str(legacy_path)) == legacy_rows
    legacy_md5 = _md5(str(legacy_path))
    legacy.close() if hasattr(legacy, "close") else None
    monkeypatch.setattr(conv_module, "_LEGACY_DB_PATH", str(legacy_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("CONVERSATION_DB_PATH", raising=False)

    adopted = ConversationStore()
    try:
        assert adopted.db_path == str(tmp_path / "data" / "conversation_store.db")
        assert _row_count(adopted.db_path) == legacy_rows
        assert _md5(adopted.db_path) == legacy_md5, "领养必须是逐字节复制"
        assert os.path.isfile(str(legacy_path)), "旧文件留作备份，不删除"
        # 重启后历史仍在：同一默认路径读回。
        adopted2 = ConversationStore()
        assert _row_count(adopted2.db_path) == legacy_rows
    finally:
        adopted.close() if hasattr(adopted, "close") else None


def test_backup_restore_drill(monkeypatch, tmp_path):
    """备份恢复演练：旧库备份 md5/行数、迁移后行数、恢复后行数三方一致。"""
    legacy_path = tmp_path / "legacy.db"
    legacy = ConversationStore(db_path=str(legacy_path))
    legacy.append_turn("jarvis-alice-s1", 1, "演练第一句", "演练第一答")
    legacy.append_turn("jarvis-alice-s1", 2, "演练第二句", "演练第二答")
    legacy.close() if hasattr(legacy, "close") else None
    old_backup = tmp_path / "old-backup.db"
    shutil.copy2(str(legacy_path), str(old_backup))
    old_md5, old_rows = _md5(str(old_backup)), _row_count(str(old_backup))

    monkeypatch.setattr(conv_module, "_LEGACY_DB_PATH", str(legacy_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("CONVERSATION_DB_PATH", raising=False)
    migrated = ConversationStore()
    migrated_rows = _row_count(migrated.db_path)
    migrated.close() if hasattr(migrated, "close") else None
    assert migrated_rows == old_rows

    # 恢复：删掉已迁移的库，从备份拷回，行数与 md5 与备份一致。
    os.unlink(migrated.db_path)
    shutil.copy2(str(old_backup), migrated.db_path)
    restored = ConversationStore()
    restored_rows = _row_count(restored.db_path)
    restored.close() if hasattr(restored, "close") else None
    assert restored_rows == old_rows
    assert _md5(migrated.db_path) == old_md5


def test_gateway_main_defaults_jarvis_data_dir(monkeypatch, tmp_path):
    """网关启动默认导出 JARVIS_DATA_DIR；显式设置时不动。"""
    from src.gateway.__main__ import _ensure_default_data_dir
    from src.common.integrity_key import resolve_data_dir

    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    _ensure_default_data_dir()
    assert os.environ["JARVIS_DATA_DIR"] == str(resolve_data_dir())
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "explicit"))
    _ensure_default_data_dir()
    assert os.environ["JARVIS_DATA_DIR"] == str(tmp_path / "explicit")
