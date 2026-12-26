"""图标核查守卫（2026-12-26 icon-check）。

真缺陷：_write_ico 源缺失静默 return False，stage/build 两条出包路
只少打一行日志照样出包，装完快捷方式/卸载图标断链；且
_INSTALL_REQUIRED_PATHS 不含 assets/jarvis.ico 与 PWA/tray 图标，
装后哈希自检也拦不住。本守卫钉住：图标源缺失/损坏即拒绝出包、
安装必备清单含图标、仓内 ICO 七档帧合法。
"""
from __future__ import annotations

import importlib.util
import sys
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _stage():
    spec = importlib.util.spec_from_file_location(
        "stage_payload_icon", ROOT / "packaging" / "stage_payload.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_write_ico_missing_source_refuses_packaging(tmp_path):
    stage = _stage()
    with pytest.raises(SystemExit):
        stage._write_ico(tmp_path / "nope.ico", tmp_path / "out.ico")
    assert not (tmp_path / "out.ico").exists()


def test_write_ico_corrupt_source_refuses_packaging(tmp_path):
    stage = _stage()
    bad = tmp_path / "bad.ico"
    bad.write_bytes(b"not-an-icon-at-all")
    with pytest.raises(SystemExit):
        stage._write_ico(bad, tmp_path / "out.ico")
    truncated = tmp_path / "trunc.ico"
    good = (ROOT / "packaging/assets/jarvis-app.ico").read_bytes()
    truncated.write_bytes(good[:200])
    with pytest.raises(SystemExit):
        stage._write_ico(truncated, tmp_path / "out2.ico")


def test_write_ico_valid_copies_byte_identical(tmp_path):
    stage = _stage()
    out = tmp_path / "assets" / "jarvis.ico"
    assert stage._write_ico(stage.APP_ICON_ICO, out) is True
    assert out.read_bytes() == stage.APP_ICON_ICO.read_bytes()


def test_install_required_paths_include_icons():
    stage = _stage()
    for rel in (
        "assets/jarvis.ico",
        "ui2-workbench/manifest.webmanifest",
        "ui2-workbench/icons/icon-192.png",
        "ui2-workbench/icons/icon-512.png",
        "src/desktop/assets/xiaotie.ico",
        "src/desktop/assets/tray/idle.ico",
        "src/desktop/assets/tray/working.ico",
        "src/desktop/assets/tray/waiting.ico",
        "src/desktop/assets/tray/error.ico",
        "src/desktop/assets/tray/stopped.ico",
    ):
        assert rel in stage._INSTALL_REQUIRED_PATHS, rel


def test_repo_icos_have_seven_valid_frames():
    for rel in (
        "assets/jarvis.ico",
        "packaging/assets/jarvis-app.ico",
        "src/desktop/assets/xiaotie.ico",
        "src/desktop/assets/tray/idle.ico",
        "src/desktop/assets/tray/working.ico",
        "src/desktop/assets/tray/waiting.ico",
        "src/desktop/assets/tray/error.ico",
        "src/desktop/assets/tray/stopped.ico",
    ):
        data = (ROOT / rel).read_bytes()
        reserved, kind, count = struct.unpack("<HHH", data[:6])
        assert (reserved, kind) == (0, 1), rel
        sizes = []
        for i in range(count):
            entry = data[6 + i * 16: 6 + (i + 1) * 16]
            size, offset = struct.unpack("<II", entry[8:16])
            assert offset + size <= len(data), rel
            assert data[offset:offset + 4] == b"\x89PNG", rel
            sizes.append(entry[0] or 256)
        assert sizes == [16, 20, 24, 32, 48, 64, 256], (rel, sizes)
