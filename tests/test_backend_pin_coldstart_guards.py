"""切换钉版 + 冷启动守卫（2026-12-29 线3）。

判定层守卫：钉版清单与 lazy 回填接线形状；真接通证据在 journal 真测。
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_requirements_fully_pinned_with_hashes():
    text = (ROOT / "requirements.txt").read_text()
    pkgs = re.findall(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)", text, re.M)
    assert len(pkgs) >= 200
    assert text.count("--hash=sha256:") >= len(pkgs)
    names = {n.lower() for n, _ in pkgs}
    assert {"fastapi", "uvicorn", "tenacity"} <= names


def test_pin_doc_names_venv_trap_and_switch():
    doc = (ROOT / "docs/BACKEND-CUTOVER-PIN-20261229.md").read_text()
    assert "tenacity==9.1.4" in doc
    assert "JARVIS_LAZY_ROUTES=true" in doc
    assert "CI 未绿不切换" in doc


def test_lazy_backfills_and_health_routes_loading_wired():
    main = (ROOT / "src/gateway/main.py").read_text()
    health = (ROOT / "src/gateway/health.py").read_text()
    assert "jarvis-lazy-backfills" in main
    assert "_deferred_startup_backfills()" in main
    assert '"routes_loading": routes_loading' in health


def test_lazy_switch_direct_env_read():
    main = (ROOT / "src/gateway/main.py").read_text()
    assert "def _lazy_routes_enabled()" in main
    assert main.count("_lazy_routes_enabled()") >= 3
