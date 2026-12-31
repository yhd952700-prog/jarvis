"""Dual-engine TWA status core: TS sole authority, fail closed."""
from __future__ import annotations

import json
import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.twa_status import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.twa_status as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _write_pwa(tmp_path, manifest, files=()):
    (tmp_path / "manifest.webmanifest").write_text(
        json.dumps(manifest), encoding="utf-8")
    for name in files:
        (tmp_path / name).write_bytes(b"png")
    return tmp_path


def test_inspect_pwa_judges_through_ts_core(ts_core, tmp_path):
    from src.twa.status import inspect_pwa

    good = _write_pwa(tmp_path, {
        "name": "Jarvis", "display": "standalone", "theme_color": "#000",
        "icons": [
            {"sizes": "512x512", "purpose": "any", "src": "/icon-512.png"},
            {"sizes": "512x512", "purpose": "maskable",
             "src": "icon-512-maskable.png"},
        ],
    }, files=("icon-512.png", "icon-512-maskable.png"))
    result = inspect_pwa(good)
    assert result["ready"] is True
    assert result["icons_ok"] is True
    assert result["missing"] == []

    bad = _write_pwa(tmp_path, {
        "name": "Jarvis", "display": "browser",
        "icons": [{"sizes": "512x512", "src": "gone.png"}],
    })
    result = inspect_pwa(bad)
    assert result["ready"] is False
    assert result["icons_ok"] is False
    assert result["missing"] == [
        "manifest 的 display 不是 standalone",
        "图标文件不在位：gone.png",
        "manifest 缺 512x512 maskable 图标条目",
    ]
    assert inspect_pwa(None)["missing"] == ["找不到正在服务的 console 目录"]


def test_inspect_kit_and_summarize_through_ts_core(ts_core, tmp_path):
    from src.twa.status import inspect_kit

    (tmp_path / "build-twa.ps1").write_text("x", encoding="utf-8")
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    (tmp_path / "twa-manifest.json").write_text(json.dumps(
        {"packageId": "com.example.app", "host": "jarvis.example.com"}),
        encoding="utf-8")
    (tmp_path / "assetlinks.json").write_text(json.dumps(
        [{"target": {"sha256_cert_fingerprints": ["REPLACE_ME"]}}]),
        encoding="utf-8")
    result = inspect_kit(tmp_path)
    assert result["present"] is True
    assert result["host_configured"] is False
    assert result["assetlinks_filled"] is False
    assert result["keystore_present"] is False

    (tmp_path / "twa-manifest.json").write_text(json.dumps(
        {"packageId": "com.example.app", "host": "jarvis.tailnet.ts.net"}),
        encoding="utf-8")
    (tmp_path / "assetlinks.json").write_text(json.dumps(
        [{"target": {"sha256_cert_fingerprints": ["AA:BB"]}}]),
        encoding="utf-8")
    result = inspect_kit(tmp_path)
    assert result["host_configured"] is True
    assert result["assetlinks_filled"] is True
    assert inspect_kit(tmp_path / "absent")["present"] is False


def test_core_unavailable_fails_closed(monkeypatch, tmp_path):
    import src.dual_engine.twa_status as contract
    from src.dual_engine.twa_status import TwaStatusClient
    from src.twa.status import inspect_pwa

    def down(request):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(
        contract, "default_client", lambda: TwaStatusClient(down))
    from src.dual_engine.computer import SidecarUnavailableError

    with pytest.raises(SidecarUnavailableError):
        inspect_pwa(tmp_path)


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.twa_status import TwaStatusRefusalError

    with pytest.raises(TwaStatusRefusalError):
        ts_core.call("summarize", "global_legacy", {
            "space_id": "other-space", "pwa_ready": True,
            "kit_present": True, "host_configured": True,
            "keystore_present": False, "assetlinks_filled": True,
        })
    outcome = ts_core.call("summarize", "global_legacy", {
        "pwa_ready": True, "kit_present": True, "host_configured": True,
        "keystore_present": True, "assetlinks_filled": False,
    })
    # Old quirk: keystore warning + unfilled assetlinks do not block
    # ready_to_build, and both steps surface in order.
    assert outcome["ready_to_build"] is True
    assert outcome["step_kinds"] == [
        "keystore_warning", "assetlinks_unfilled"]
