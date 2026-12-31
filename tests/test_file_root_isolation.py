"""文件根隔离守卫（live20 补验缺陷：JARVIS_DATA_DIR 不隔离文件根）。

口径：JARVIS_WORKSPACE_ROOT（显式）> JARVIS_DATA_DIR/workspace（隔离
实例随数据隔离）> 历史默认根（未设变量行为不变）。终端工作根同口径。
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from src.ai.workspace import default_root, resolve_in_workspace, workspace_root
from src.computer.terminal.workspace import default_workspace_root

_ENV_NAMES = (
    "JARVIS_WORKSPACE_ROOT", "LIUHAO_WORKSPACE_ROOT",
    "JARVIS_DATA_DIR", "LIUHAO_DATA_DIR",
    "JARVIS_TERMINAL_WORKSPACE_ROOT", "LIUHAO_TERMINAL_WORKSPACE_ROOT",
)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in _ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_data_dir_isolates_file_root(monkeypatch, tmp_path):
    data = tmp_path / "data"
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data))
    root = Path(workspace_root())
    assert root == (data / "workspace").resolve() or root == data / "workspace"
    # 真文件根不在解析结果里，隔离实例读写落隔离根内。
    assert "Jarvis-Workspace" not in str(root)
    target = resolve_in_workspace("notes/hello.txt")
    assert str(target).startswith(str(root))


def test_explicit_workspace_root_wins_over_data_dir(monkeypatch, tmp_path):
    explicit = tmp_path / "explicit"
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(explicit))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    assert Path(workspace_root()) == explicit


def test_default_unchanged_without_env():
    assert workspace_root() == os.path.abspath(default_root())


def test_legacy_data_dir_name_also_isolates(monkeypatch, tmp_path):
    data = tmp_path / "legacy-data"
    monkeypatch.setenv("LIUHAO_DATA_DIR", str(data))
    assert Path(workspace_root()) == data / "workspace"


def test_terminal_root_follows_data_dir(monkeypatch, tmp_path):
    data = tmp_path / "data"
    monkeypatch.setenv("JARVIS_DATA_DIR", str(data))
    assert default_workspace_root() == data / "terminal-workspaces"


def test_terminal_explicit_wins_and_default_unchanged(monkeypatch, tmp_path):
    explicit = tmp_path / "term"
    monkeypatch.setenv("JARVIS_TERMINAL_WORKSPACE_ROOT", str(explicit))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    assert default_workspace_root() == explicit
    monkeypatch.delenv("JARVIS_TERMINAL_WORKSPACE_ROOT")
    monkeypatch.delenv("JARVIS_DATA_DIR")
    assert default_workspace_root() == (
        Path.home() / ".jarvis" / "terminal-workspaces")
