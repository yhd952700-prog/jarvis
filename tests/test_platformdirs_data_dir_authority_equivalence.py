"""platformdirs 平台数据目录唯一权威等价/负测（全球扩展第十四批分片 A）。

旧面三套手写平台基目录解析（替换前探针实测）：
- ``src.common.env_compat._platform_base``：nt 取 LOCALAPPDATA、其余取
  XDG_DATA_HOME 或 ~/.local/share（macOS 亦落 ~/.local/share，非平台惯例）。
- ``src.gateway.device_sessions._data_dir`` 与
  ``scripts/ops/lan_relay._data_dir``：同逻辑复制两份，且不认
  LIUHAO_DATA_DIR / 旧目录回退，与 platform_data_dir 可指向不同目录
  （relay.secret 与其余数据分家）。
- 相对路径 XDG_DATA_HOME 被原样采用，resolve 后随 cwd 漂移（数据落点
  不确定）；XDG 规范要求相对路径忽略。

新单出口 ``src.common.platform_dirs.user_data_base`` 委托 platformdirs
（MIT，锁 4.14.5）：Windows LOCALAPPDATA、Linux XDG（相对值忽略）、
macOS ~/Library/Application Support；env_compat 在其上保新/旧名目录
组合与旧目录回退（macOS 旧 ~/.local/share 落点存在时继续用，不丢数据）。
device_sessions 与 lan_relay 共用 platform_data_dir 同一出口。
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

from src.common import env_compat
from src.common.env_compat import platform_data_dir

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_DATA_DIR", raising=False)
    monkeypatch.delenv("XDG_DATA_HOME", raising=False)


def test_xdg_absolute_honored(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert platform_data_dir() == (tmp_path / "xdg" / "jarvis").resolve()


def test_home_fallback(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert platform_data_dir() == (
        tmp_path / ".local" / "share" / "jarvis").resolve()


def test_relative_xdg_ignored_fail_closed(monkeypatch, tmp_path):
    """相对 XDG_DATA_HOME 必须忽略（旧手写版随 cwd 漂移）。"""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", "relative/xdg")
    assert platform_data_dir() == (
        tmp_path / ".local" / "share" / "jarvis").resolve()


def test_legacy_dir_fallback_and_new_preferred(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    legacy = tmp_path / "liuhao"
    legacy.mkdir()
    assert platform_data_dir() == legacy.resolve()
    new = tmp_path / "jarvis"
    new.mkdir()
    assert platform_data_dir() == new.resolve()


def test_explicit_env_still_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "explicit"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert platform_data_dir() == (tmp_path / "explicit").resolve()


def test_device_sessions_shares_single_outlet(monkeypatch, tmp_path):
    """relay 数据目录与 platform_data_dir 同一出口（含旧名 env 回退）。"""
    from src.gateway import device_sessions

    monkeypatch.setenv("LIUHAO_DATA_DIR", str(tmp_path / "legacy"))
    assert device_sessions._data_dir() == platform_data_dir()


def test_lan_relay_shares_single_outlet(monkeypatch, tmp_path):
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(tmp_path / "legacy"))
    spec = importlib.util.spec_from_file_location(
        "lan_relay_under_test14", ROOT / "scripts" / "ops" / "lan_relay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module._data_dir() == platform_data_dir()


def test_platformdirs_single_import_outlet():
    """platformdirs 只许 src/common/platform_dirs.py 一处 import。"""
    hits = []
    for base in (ROOT / "src", ROOT / "scripts"):
        for path in base.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods = [node.module]
                if any(m.split(".")[0] == "platformdirs" for m in mods):
                    hits.append(str(path.relative_to(ROOT)))
    assert hits == ["src/common/platform_dirs.py"]


def test_no_handwritten_platform_base_left():
    """三处手写 LOCALAPPDATA/XDG 基目录解析已删（env_compat 旧名回退
    字面量与 app_data_dir 的 LOCALAPPDATA-or-home 契约不在此列）。"""
    assert not hasattr(env_compat, "_platform_base")
    for rel in ("src/gateway/device_sessions.py", "scripts/ops/lan_relay.py"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "XDG_DATA_HOME" not in text, rel
        assert "LOCALAPPDATA" not in text, rel
