"""console 退役改指守卫（第四批片D，docs/console-retirement-20261219.md）。

ui2 是唯一前端权威：构建时间、安装诊断、TWA PWA 就绪度都先读 ui2，
旧 console 只作回滚回落；/console 旧前缀命中必须计数观察，删除批
以观察归零为门。
"""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.desktop import diagnostics
from src.desktop.about import _build_time
from src.desktop.window_icon import MASCOT_PNG_CANDIDATES, mascot_png_path
from src.gateway.console_static import legacy_console_observation, mount_console
from src.twa.status import inspect_pwa


def _write_index(root: Path, rel: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("<html></html>", encoding="utf-8")
    return path


def test_build_time_prefers_ui2_over_legacy_console(tmp_path: Path) -> None:
    _write_index(tmp_path, "console/index.html")
    _write_index(tmp_path, "ui2-workbench/index.html")
    _value, source = _build_time(tmp_path)
    assert source == "ui2_workbench"


def test_build_time_falls_back_to_legacy_console(tmp_path: Path) -> None:
    _write_index(tmp_path, "console/index.html")
    _value, source = _build_time(tmp_path)
    assert source == "console_dist"


def test_installed_required_entries_include_ui2() -> None:
    entries = [rel for rel, _kind in diagnostics._INSTALLED_REQUIRED_ENTRIES]
    assert "ui2-workbench/index.html" in entries
    # 回滚面存续期间旧项保留，删除批四处同步原子移除。
    assert "console/index.html" in entries


def test_twa_inspect_pwa_accepts_ui2_manifest(tmp_path: Path) -> None:
    (tmp_path / "icons").mkdir()
    (tmp_path / "icons" / "icon-512.png").write_bytes(b"png")
    (tmp_path / "manifest.webmanifest").write_text(
        json.dumps(
            {
                "name": "JARVIS 工作台",
                "display": "standalone",
                "icons": [
                    {"src": "icons/icon-512.png", "sizes": "512x512", "purpose": "any"},
                    {"src": "icons/icon-512.png", "sizes": "512x512", "purpose": "maskable"},
                ],
            }
        ),
        encoding="utf-8",
    )
    result = inspect_pwa(tmp_path)
    assert result["ready"] is True, result["missing"]


def test_legacy_console_prefix_hits_are_counted(tmp_path: Path) -> None:
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/console/").status_code == 200
        assert client.get("/console/some/route").status_code == 200
        # 根路径是 ui2，不计入旧前缀观察。
        assert client.get("/").status_code == 200
    assert app.state.legacy_console_hits == 2
    assert legacy_console_observation(app) == {
        "prefix_hits": 2,
        "root_fallback_hits": 0,
        "default_entry": "ui2",
    }


def test_root_legacy_asset_fallback_is_counted_separately(
    tmp_path: Path,
) -> None:
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    (console_dir / "legacy-only.js").write_text("x", encoding="utf-8")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/legacy-only.js").status_code == 200
        assert client.get("/").status_code == 200
    observation = legacy_console_observation(app)
    assert observation["prefix_hits"] == 0
    assert observation["root_fallback_hits"] == 1


def test_mascot_png_no_longer_depends_on_legacy_console_tree() -> None:
    assert all(
        "console" not in candidate.parts
        and "console-src" not in candidate.parts
        for candidate in MASCOT_PNG_CANDIDATES
    )
    path = mascot_png_path()
    assert path is not None
    assert path.name == "jarvis-soft-companion.png"
    assert path.stat().st_size == 82958


def test_step8_zero_reference_surfaces_stay_zero() -> None:
    """第六批片C 步8 证据锁：已清零面不得回潮（删树前置证据）。

    ui2 作者源与 islands 组件层不引用旧 console 主题/源码树；
    插件与集成面不引用旧 console。任一回潮即红，删除批据此复扫。
    """
    root = Path(__file__).resolve().parents[1]
    needles = ("console-src", "console/theme", "console/assets",
               "console/index")
    surfaces = [root / "ui2-clean" / "index.html"]
    surfaces += sorted((root / "frontend" / "src").rglob("*.tsx"))
    surfaces += sorted((root / "frontend" / "src").rglob("*.ts"))
    for path in surfaces:
        text = path.read_text(encoding="utf-8")
        for needle in needles:
            assert needle not in text, (path, needle)
    for base in ("src/plugins", "src/integrations"):
        for path in sorted((root / base).rglob("*.py")):
            assert "console" not in path.read_text(encoding="utf-8"), path
