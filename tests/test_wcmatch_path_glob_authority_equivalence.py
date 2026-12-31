"""wcmatch 受保护路径 glob 唯一权威等价/负测（全球扩展第十三批分片 A）。

旧面两套手写实现语义不一致（替换前探针实测）：
- ``src.upgrade.archive.is_protected`` 只认字面前缀 + ``*.pem`` 后缀：
  ``dat*`` / ``data/*.pem`` / ``secrets/**`` 配置 glob 静默无效（False），
  大小写敏感（``DATA/x`` vs ``data``、``cert.PEM`` vs ``*.pem`` 均 False，
  Windows 大小写不敏感文件系统上可绕过保护）。
- ``src.upgrade.separation._protected`` 用 fnmatch 整串：``*`` 跨 ``/``，
  ``data/*.pem`` 误覆盖 ``data/a/b.pem``（True），且 ``dat*`` 在审计面
  覆盖 ``data2/secret`` 而归档写入/陈旧清理并不保护——审计与执行不一致。

新单出口 ``src.common.path_glob.protected_path_match`` 委托 wcmatch
（MIT，锁 13.0.1）：pathname 语义 ``*`` 不跨 ``/``、``**`` 跨层、祖先
目录命中即保护、``*.pem`` 后缀式任意深度、大小写不敏感 fail-closed、
点文件可匹配。archive 与 separation 共用同一出口，保默认 protected
清单与调用方契约。
"""

from __future__ import annotations

import pytest

from src.common.path_glob import protected_path_match
from src.upgrade.archive import is_protected
from src.upgrade.separation import audit_program_data_separation

DEFAULTS = (".git", ".venv", "node_modules", "data", ".env", "secrets",
            "*.pem", "*.key", "*.crt")


@pytest.mark.parametrize("rel,pats", [
    # 默认清单契约（两套旧实现一致处逐值保留）
    ("data", DEFAULTS),
    ("data/state.db", DEFAULTS),
    (".git/config", DEFAULTS),
    (".venv/lib/x.py", DEFAULTS),
    ("node_modules/pkg/index.js", DEFAULTS),
    (".env", DEFAULTS),
    ("secrets/token.txt", DEFAULTS),
    ("cert.pem", DEFAULTS),
    ("a/b/cert.pem", DEFAULTS),
    ("keys/id.key", DEFAULTS),
    ("tls/server.crt", DEFAULTS),
    # 祖先目录命中即保护
    ("data/sub/deep/x", ("data/sub",)),
    ("data/sub/x", ("data/*",)),
    ("secrets/a/b/c", ("secrets/**",)),
    ("data/cert.pem", ("data/*.pem",)),
    ("data2/secret", ("dat*",)),          # 单段 glob 锚定顶层段，两面同义
    ("database/x", ("data*",)),
    ("cert.pem/inner.txt", ("*.pem",)),
    # glob 字符类/问号（旧 separation fnmatch 支持、archive 不支持）
    ("data1/x", ("data[0-9]",)),
    ("data/x", ("dat?",)),
    ("a/secrets/x", ("**/secrets",)),
    # 大小写不敏感 fail-closed（旧两套在 POSIX 均漏，Windows 可绕过）
    ("DATA/x", ("data",)),
    ("Secrets/token.txt", DEFAULTS),
    ("cert.PEM", DEFAULTS),
    # 点文件可被 * 匹配（旧 fnmatch 契约）
    (".env", ("*",)),
    (".pem", ("*.pem",)),
    # 反斜杠/尾斜杠归一
    ("data\\state.db", ("data",)),
    ("data/state.db", ("data/",)),
    ("data/state.db", ("./data",)),
])
def test_protected_matches(rel, pats):
    assert protected_path_match(rel, pats) is True
    assert is_protected(rel, pats) is True


@pytest.mark.parametrize("rel,pats", [
    ("userdata", ("data",)),
    ("userdata/x", DEFAULTS),
    ("src/main.py", DEFAULTS),
    ("config/.env", (".env",)),          # 平名锚定顶层，旧契约保留
    ("src/data/x", ("data",)),           # 同上，不任意深度
    ("data/sub/x", ("data/*.pem",)),      # * 不跨 /，旧 separation 跨层误覆盖已治
    ("a/b/secret", ("*/secret",)),
    ("cert.pem.bak", DEFAULTS),
    ("cert.pems", DEFAULTS),
    ("a/b.txt", ("*.pem",)),
    ("", DEFAULTS),
    (".", DEFAULTS),
    ("data/x", ()),
    ("data/x", ("", "  ", "/")),
])
def test_unprotected_matches(rel, pats):
    assert protected_path_match(rel, pats) is False
    assert is_protected(rel, pats) is False


def test_star_does_not_cross_separator_but_globstar_does():
    # data/* 只覆盖一层子目录本身，靠祖先命中保护其下文件；
    # 但 data/*.pem 不得误伤更深层的 pem（pathname 语义）。
    assert protected_path_match("data/a/b.pem", ("data/*.pem",)) is False
    assert protected_path_match("data/a/b.pem", ("data/**/*.pem",)) is True
    assert protected_path_match("data/a/b.pem", ("data/**",)) is True


def test_separation_audit_uses_same_authority(tmp_path):
    app = tmp_path / "Jarvis"
    # dat* 单段 glob 锚定顶层段：审计与 archive 执行面同义覆盖 data2，
    # 但不覆盖 userdata（fail-closed 不误报）。
    audit = audit_program_data_separation(
        app_root=app, data_dir=app / "data2", protected_paths=("dat*",)
    )
    assert audit["ok"] and audit["layout"] == "portable"
    audit = audit_program_data_separation(
        app_root=app, data_dir=app / "userdata", protected_paths=("dat*",)
    )
    assert not audit["ok"]
    # 配置 glob 在审计与执行两面同义：secrets/** 真覆盖。
    audit = audit_program_data_separation(
        app_root=app, data_dir=app / "secrets" / "db",
        protected_paths=("secrets/**",),
    )
    assert audit["ok"] and audit["layout"] == "portable"
    # 默认便携形态契约不变。
    audit = audit_program_data_separation(
        app_root=app, data_dir=app / "data", protected_paths=("data",)
    )
    assert audit["ok"] and audit["layout"] == "portable"
