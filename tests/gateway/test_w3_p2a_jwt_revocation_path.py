"""Wave 3 P2(a)：JWT 吊销库默认路径改到用户数据目录（裁定 W2M-4，与 P0-8 同口径）。

验收：
- 未显式设置时，默认路径在用户数据目录，不在仓库根；
- 显式路径优先级不变：JARVIS_JWT_REVOCATION_DB > JARVIS_DATA_DIR；
- 仓库根旧库一次性领养：旧吊销记录不因改路径而复活，旧文件留作备份；
- 显式路径时不领养旧库。
"""

from __future__ import annotations

import os
import sqlite3

import pytest

from src.security import jwt_handler as jh_module
from src.security.jwt_handler import RevocationStore, _default_revocation_path

_REPO_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(jh_module.__file__)))
)


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """隔离环境变量：JARVIS_DATA_DIR 指向临时目录，显式吊销库路径清空。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.delenv("JARVIS_JWT_REVOCATION_DB", raising=False)
    return tmp_path


def test_default_path_is_user_data_dir(clean_env, tmp_path):
    """未显式设置时，默认路径在用户数据目录，不在仓库根。"""
    path = _default_revocation_path()
    assert path == str(tmp_path / "data" / "jarvis_jwt_revocation.db"), path
    assert not path.startswith(_REPO_ROOT + os.sep), "默认路径不得在仓库根"
    assert os.path.basename(path) != ".jarvis_jwt_revocation.db"


def test_explicit_env_var_wins(monkeypatch, tmp_path):
    """显式路径优先级不变：JARVIS_JWT_REVOCATION_DB > JARVIS_DATA_DIR。"""
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "custom-revoked.db")
    )
    assert _default_revocation_path() == str(tmp_path / "custom-revoked.db")
    monkeypatch.delenv("JARVIS_JWT_REVOCATION_DB")
    assert _default_revocation_path() == str(
        tmp_path / "data" / "jarvis_jwt_revocation.db"
    )


def test_default_store_writes_to_user_data_dir_not_repo_root(
    clean_env, tmp_path
):
    """默认构造的 RevocationStore 落盘在用户数据目录；仓库根不产生旧文件。"""
    legacy = os.path.join(_REPO_ROOT, ".jarvis_jwt_revocation.db")
    existed_before = os.path.exists(legacy)
    store = RevocationStore()
    assert store.path == str(tmp_path / "data" / "jarvis_jwt_revocation.db")
    assert os.path.isfile(store.path)
    assert os.path.exists(legacy) == existed_before, (
        "默认构造不得在仓库根新建吊销库"
    )


def test_legacy_repo_root_db_is_adopted(clean_env, tmp_path, monkeypatch):
    """仓库根旧库一次性领养：旧吊销记录仍生效，旧文件留作备份不删除。"""
    legacy_path = tmp_path / "legacy-revocation.db"
    legacy = RevocationStore(path=str(legacy_path))
    legacy.add("jti-old-1", kind="refresh", expires_at=9999999999.0, subject="alice")
    assert legacy.contains("jti-old-1", "refresh")
    monkeypatch.setattr(
        jh_module, "_LEGACY_REVOCATION_DB_PATH", str(legacy_path)
    )
    new_path = tmp_path / "data" / "jarvis_jwt_revocation.db"
    assert not new_path.exists()
    adopted = RevocationStore()
    assert adopted.path == str(new_path)
    assert new_path.is_file()
    assert adopted.contains("jti-old-1", "refresh"), (
        "旧吊销记录必须随领养生效，否则已吊销令牌会复活"
    )
    assert legacy_path.is_file(), "旧文件留作备份，不删除"
    # 第二次构造不再重复领养：新库已有内容时旧库改动不覆盖新库。
    legacy.add("jti-old-2", kind="refresh", expires_at=9999999999.0, subject="alice")
    again = RevocationStore()
    assert not again.contains("jti-old-2", "refresh")


def test_explicit_path_does_not_adopt_legacy(monkeypatch, tmp_path):
    """显式路径时不领养旧库：调用方指定的落点不被悄悄拷入旧数据。"""
    legacy_path = tmp_path / "legacy-revocation.db"
    legacy = RevocationStore(path=str(legacy_path))
    legacy.add("jti-old-9", kind="refresh", expires_at=9999999999.0, subject="alice")
    monkeypatch.setattr(
        jh_module, "_LEGACY_REVOCATION_DB_PATH", str(legacy_path)
    )
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    explicit = str(tmp_path / "explicit.db")
    store = RevocationStore(path=explicit)
    assert store.path == explicit
    assert not store.contains("jti-old-9", "refresh")


def test_revoked_rows_visible_across_instances(clean_env, tmp_path):
    """默认路径下吊销仍跨实例可见（重启/多 worker 不复活）。"""
    first = RevocationStore()
    first.add("jti-x", kind="access", expires_at=9999999999.0, subject="bob")
    second = RevocationStore()
    assert second.contains("jti-x", "access")
    assert second.path == first.path
