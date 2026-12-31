"""旧 console 树删除守卫（2026-12-24 Hughes「可以清掉」裁定）。

B19/B20 清除：console/（产物）与 console-src/（源）双树已原子删除，
ui2-workbench 是唯一前端。守卫断言旧树/旧路由/旧构建面不复活；
旧安装清理面（installer 清 console\\assets、upgrade prune）不在此列，
那是清旧包本身。
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.console_static import mount_console

ROOT = Path(__file__).resolve().parents[1]


def test_old_console_trees_absent() -> None:
    assert not (ROOT / "console").exists()
    assert not (ROOT / "console-src").exists()


def test_old_console_build_surfaces_absent() -> None:
    for rel in (
        "packaging/build_console.py",
        "packaging/console_provenance.py",
        "scripts/resign_console.py",
    ):
        assert not (ROOT / rel).exists(), rel
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY --chown=app:app console/" not in dockerfile
    ps1 = (ROOT / "packaging/build_windows_installer.ps1").read_text(
        encoding="utf-8-sig")
    assert "BuildFrontendFromSource" not in ps1
    assert "--console-dist" not in ps1


def test_legacy_console_route_is_honest_404(tmp_path: Path) -> None:
    ui2 = tmp_path / "ui2-workbench"
    ui2.mkdir()
    (ui2 / "index.html").write_text(
        "<html><head></head><body>ui2</body></html>", encoding="utf-8")
    app = FastAPI()
    mount_console(app, ui2_dir=ui2)
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert "ui2" in client.get("/").text
        assert client.get("/console/").status_code == 404
        assert client.get("/console/some/route").status_code == 404
        assert client.post("/console/x").status_code == 404
        # 根 SW 自注销脚本：旧注册清缓存后 unregister。
        sw = client.get("/sw.js")
        assert sw.status_code == 200
        assert "unregister" in sw.text
    assert app.state.default_entry == "ui2"
    assert not hasattr(app.state, "legacy_console_hits")
