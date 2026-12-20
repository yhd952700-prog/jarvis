"""python-dotenv .env/app.env 文件解析唯一权威等价/负测（全球扩展第十六批分片 B）。

旧面五处手写 partition/split("=",1)+strip 引号解析：config_manager
._load_env_file、security.app_env_secrets._env_value_parts、
backup.backup_manager._env_value_parts、security.jwt_handler
._migrate_app_env_secret 前缀匹配、upgrade.compat._read_app_env/
_downgrade_app_env（后者连引号/空白都不剥）。探针实测旧缺陷：
export 前缀使密钥行整行漏认（SECRET_KEY 不注入不迁移、备份抽取
漏掉 DPAPI 密文、JWT 明文不迁移）、行内注释并入值、strip('"')
剥掉值首尾全部引号字符（''a'' 变 a）、未闭合引号被当合法值、
compat 引号包裹的 DPAPI 密文漏检降级面。新单出口
src.common.env_file 委托 python-dotenv（已声明已入锁、
desktop/service load_dotenv 同一权威），interpolate=False 绝不
展开 ${VAR}（密钥字面保真、不把进程环境泄进备份/配置）。
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.common.env_file import parse_env_line, parse_env_text


# --- 单出口等价：旧面正确解析的形态逐值不变 ---


@pytest.mark.parametrize(
    "body,expected",
    [
        ("KEY=value", ("KEY", "value")),
        (" KEY = value ", ("KEY", "value")),
        ('KEY="a b"', ("KEY", "a b")),
        ("KEY='a b'", ("KEY", "a b")),
        ("KEY=va=lue", ("KEY", "va=lue")),
        ("KEY=", ("KEY", "")),
        ("KEY=  ", ("KEY", "")),
        ("KEY=a b", ("KEY", "a b")),
        ("KEY=value#notcomment", ("KEY", "value#notcomment")),
        ("KEY=JARVIS-DPAPI-1:abc+/=", ("KEY", "JARVIS-DPAPI-1:abc+/=")),
        ('KEY=" spaced "', ("KEY", " spaced ")),
        ("exportKEY=value", ("exportKEY", "value")),
        ("KEY-NAME=value", ("KEY-NAME", "value")),
        ("KEY.NAME=value", ("KEY.NAME", "value")),
    ],
)
def test_parse_env_line_equivalence(body, expected):
    assert parse_env_line(body) == expected


# --- 新判定：旧手写漏认/误读、dotenv 标准语义 ---


@pytest.mark.parametrize(
    "body,expected",
    [
        ("export KEY=value", ("KEY", "value")),  # 旧面 name="export KEY" 漏认
        ("export  KEY = value", ("KEY", "value")),
        ("KEY=value # comment", ("KEY", "value")),  # 旧面注释并入值
        ('KEY="a" # c', ("KEY", "a")),
        ("﻿KEY=value", ("KEY", "value")),  # BOM
        ('KEY="line\\nnext"', ("KEY", "line\nnext")),  # 双引号转义
        ("KEY='line\\nnext'", ("KEY", "line\\nnext")),  # 单引号字面
        ("KEY=${HOME}/x", ("KEY", "${HOME}/x")),  # 不插值，字面保真
    ],
)
def test_parse_env_line_dotenv_semantics(body, expected):
    assert parse_env_line(body) == expected


# --- 负测：空白/注释/裸键/畸形一律 None fail-closed ---


@pytest.mark.parametrize(
    "body",
    [
        "",
        "   ",
        "#KEY=value",
        "  # comment",
        "KEY",  # 裸键无值：旧 config/compat 跳过，保跳过
        '=value',
        'KEY="unterminated',  # 旧面剥引号当合法值
        "KEY='unterminated",
        "KEY=''a''",  # 旧面 strip 引号变 a
        'KEY=""a""',
        'KEY="a"b',
    ],
)
def test_parse_env_line_fail_closed(body):
    assert parse_env_line(body) is None


def test_parse_env_text_last_wins_and_multiline():
    text = 'A=1\n# c\nB="x\ny"\nA=2\nexport C=3 # note\nBARE\n'
    assert parse_env_text(text) == {"A": "2", "B": "x\ny", "C": "3"}


def test_parse_env_text_no_interpolation(monkeypatch):
    monkeypatch.setenv("JARVIS_TEST_SECRET_LEAK", "leaked")
    assert parse_env_text("K=${JARVIS_TEST_SECRET_LEAK}\n") == {
        "K": "${JARVIS_TEST_SECRET_LEAK}"
    }


# --- 调用方契约：五处手写删除、走单出口 ---


def test_handwritten_parsers_deleted():
    import src.backup.backup_manager as backup_manager
    import src.security.app_env_secrets as app_env_secrets

    assert not hasattr(backup_manager, "_env_value_parts")
    assert not hasattr(app_env_secrets, "_env_value_parts")
    root = Path(__file__).resolve().parents[1]
    for rel in (
        "src/config_manager.py",
        "src/security/app_env_secrets.py",
        "src/backup/backup_manager.py",
        "src/security/jwt_handler.py",
        "src/upgrade/compat.py",
    ):
        text = (root / rel).read_text(encoding="utf-8")
        assert "env_file" in text, rel
        assert "strip('\"')" not in text, rel


def test_config_manager_env_file_export_and_comment(tmp_path, monkeypatch):
    import src.config_manager as config_manager

    env_file = tmp_path / ".env"
    env_file.write_text(
        'export JARVIS_X=1 # note\nJARVIS_Y="a b"\n#JARVIS_Z=9\nBARE\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(config_manager, "ENV_FILE", env_file)
    manager = object.__new__(config_manager.ConfigManager)
    manager._env_configs = {}
    manager._load_env_file()
    assert manager._env_configs == {"JARVIS_X": "1", "JARVIS_Y": "a b"}


def test_app_env_secret_export_prefix_recognized(tmp_path):
    from src.security.app_env_secrets import ensure_secret_key

    path = tmp_path / "app.env"
    path.write_text("export SECRET_KEY=plain-secret\n", encoding="utf-8")
    environ: dict[str, str] = {}
    assert ensure_secret_key(path, environ=environ) == "plain-secret"
    assert environ["SECRET_KEY"] == "plain-secret"


def test_backup_extract_export_quoted_wrapped_secret():
    from src.backup.backup_manager import _extract_env_secrets
    from src.security.encryption import wrap_machine_bound

    wrapped = wrap_machine_bound(
        b"plain-secret", purpose=b"secret-key-v1"
    ).decode("ascii")
    raw = f'export SECRET_KEY="{wrapped}"\nOTHER=1\n'.encode("utf-8")
    out, marker = _extract_env_secrets(raw)
    assert marker == {"env": ["SECRET_KEY"]}
    assert b"SECRET_KEY=plain-secret" in out
    assert b"OTHER=1" in out


def test_compat_read_app_env_quoted_wrapped(tmp_path):
    from src.security.encryption import is_machine_bound_payload, wrap_machine_bound
    from src.upgrade.compat import _read_app_env

    wrapped = wrap_machine_bound(
        b"plain-secret", purpose=b"secret-key-v1"
    ).decode("ascii")
    path = tmp_path / "app.env"
    path.write_text(f' export SECRET_KEY = "{wrapped}" # note\n', encoding="utf-8")
    values = _read_app_env(path)
    assert is_machine_bound_payload(values["SECRET_KEY"])


def test_oss_registry_dotenv_sole_authority():
    import yaml

    root = Path(__file__).resolve().parents[1]
    registry = yaml.safe_load((root / "oss-registry.yaml").read_text(encoding="utf-8"))
    entry = next(c for c in registry["components"] if c["name"] == "python-dotenv")
    assert entry["used"] == "yes"
    assert "唯一" in entry["action"]
    assert "env_file" in entry["action"]
