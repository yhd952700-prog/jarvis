"""Tray-icons judgement sole authority is the TS core
(dual257 A): src/desktop/tray_icons.py judges through
sidecar/src/tray-icons-judgement.ts via the resident
test transport injected in conftest; only typed facts cross
IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.tray_icons_judgement as contract
from src.desktop import tray_icons

def _valid_png() -> bytes:
    # icon-check-c: selection judges real bytes, fake b"x" /
    # truncated PNG no longer counts as a hit.
    import binascii, struct, zlib
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", binascii.crc32(kind + body) & 0xFFFFFFFF))
    ihdr = struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0)
    raw = b"".join(b"\x00" + b"\x00\x00\x00\xff" * 16 for _ in range(16))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _valid_ico() -> bytes:
    import struct
    png = _valid_png()
    entry = struct.pack("<BBBBHHII", 16, 16, 0, 0, 1, 32, len(png), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + png



def test_candidate_priority(tmp_path, monkeypatch):
    override = tmp_path / "override"
    monkeypatch.setenv(tray_icons.ICON_DIR_ENV, f"  {override}  ")
    dirs = tray_icons.candidate_dirs(tmp_path)
    assert dirs[0] == override
    assert dirs[1].name == "tray"
    assert dirs[2] == tmp_path / "desktop" / "tray-icons"
    monkeypatch.setenv(tray_icons.ICON_DIR_ENV, "   ")
    assert len(tray_icons.candidate_dirs(tmp_path)) == 2


def test_asset_name_and_dir_priority(tmp_path, monkeypatch):
    override = tmp_path / "override"
    override.mkdir()
    monkeypatch.setenv(tray_icons.ICON_DIR_ENV, str(override))
    data_icon = tmp_path / "desktop" / "tray-icons" / "idle.ico"
    data_icon.parent.mkdir(parents=True)
    data_icon.write_bytes(_valid_ico())
    # Packaged idle.ico beats data dir; override tray- name beats packaged.
    packaged = tray_icons.candidate_dirs(tmp_path)[1] / "idle.ico"
    assert tray_icons.asset_for("idle", tmp_path) == packaged
    (override / "tray-idle.ico").write_bytes(_valid_ico())
    assert tray_icons.asset_for("idle", tmp_path) == override / "tray-idle.ico"
    (override / "idle.ico").write_bytes(_valid_ico())
    assert tray_icons.asset_for("idle", tmp_path) == override / "idle.ico"
    assert tray_icons.asset_for("no-such-state", tmp_path) is None


def test_placeholder_write_once_and_resolve(tmp_path, monkeypatch):
    monkeypatch.delenv(tray_icons.ICON_DIR_ENV, raising=False)
    target = tray_icons.placeholder("idle", (1, 2, 3), tmp_path)
    assert target.is_file()
    mtime = target.stat().st_mtime_ns
    assert tray_icons.placeholder("idle", (9, 9, 9), tmp_path) == target
    assert target.stat().st_mtime_ns == mtime
    # Packaged asset wins in resolve, placeholder not consulted.
    assert tray_icons.resolve("idle", (1, 2, 3), tmp_path).name == "idle.ico"
    resolved = tray_icons.resolve("custom-state", (1, 2, 3), tmp_path)
    assert resolved.name == "placeholder-custom-state.ico"
    assert resolved.is_file()


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        tray_icons.candidate_dirs(tmp_path)
    with pytest.raises(contract.SidecarUnavailableError):
        tray_icons.asset_for("idle", tmp_path)
    with pytest.raises(contract.SidecarUnavailableError):
        tray_icons.placeholder("idle", (1, 2, 3), tmp_path)
