"""console 十查余项续清守卫（patch3 分片1，2026-12-21）。

十查未全过禁硬删旧树；本片只做能真迁移的余项：
配置 env 收敛到 ui2（部署/启动器/云包/冒烟/升级探针）、
selfupgrade staging 改指 frontend、出站披露改指 ui2 作者源、
打包 console present-only、动态路由非 GET 旧前缀计数、
注册/反射 src 引用面精确清单只许缩。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8", errors="ignore")


# ── 配置：部署显式指旧包清零，改钉 ui2 ─────────────────────────────

def test_deployment_pins_ui2_not_legacy_console() -> None:
    compose = _read("docker-compose.prod.yml")
    assert "JARVIS_CONSOLE_DIST" not in compose
    assert "JARVIS_UI2_DIR=/app/ui2-workbench" in compose
    gate = _read("scripts/verify_deployment_gate_vars.py")
    assert '"var": "JARVIS_UI2_DIR"' in gate
    assert '"var": "JARVIS_CONSOLE_DIST"' not in gate


def test_launchers_and_smoke_do_not_pin_legacy_console() -> None:
    for rel in (
        "scripts/launch_installed.py",
        "scripts/build_cloud_bundle.py",
        "scripts/smoke_release_ui.py",
    ):
        text = _read(rel)
        assert 'setdefault("JARVIS_CONSOLE_DIST"' not in text, rel
        assert "JARVIS_CONSOLE_DIST=" not in text, rel
        assert "JARVIS_CONSOLE_DIST=str" not in text, rel
    launch = _read("scripts/launch_installed.py")
    assert '"JARVIS_UI2_DIR"' in launch
    cloud = _read("scripts/build_cloud_bundle.py")
    assert 'setdefault("JARVIS_UI2_DIR"' in cloud


def test_upgrade_probe_points_at_ui2_first() -> None:
    probe = _read("src/upgrade/startup_probe.py")
    assert '"JARVIS_UI2_DIR"' in probe
    assert "JARVIS_CONSOLE_DIST" not in probe


# ── 插件/事件：出站披露改指 ui2 作者源 ─────────────────────────────

def test_egress_disclosure_points_at_ui2_not_legacy_pages() -> None:
    registry = _read("src/security/egress_registry.py")
    assert "console-src" not in registry
    assert "ui2-clean/index.html" in registry
    ui2 = _read("ui2-clean/index.html")
    assert "/v1/network/egress" in ui2


# ── 自升 staging：node_modules 改指 frontend ───────────────────────

def test_selfupgrade_staging_junctions_frontend_node_modules() -> None:
    staging = _read("src/selfupgrade/staging.py")
    assert '"console-src"' not in staging
    assert '"frontend" / "node_modules"' in staging


# ── 测试/打包：stage_payload console present-only ──────────────────

def test_stage_payload_ui2_only_hard_gate() -> None:
    stage = _read("packaging/stage_payload.py")
    # 旧 console 已删：打包只带 ui2，无旧包 present-only 分支。
    assert "console_present" not in stage
    assert "CANONICAL_CONSOLE_DIST" not in stage
    assert "copy_ui2_workbench" in stage
    # 签章打印不得硬取 console_files（ui2-only 签章无此键）。
    assert "console_stamp['console_files']" not in stage
    assert 'console_stamp["console_files"]' not in stage


# ── 动态路由：旧前缀已删诚实 404 ─────────────────────────

def test_legacy_prefix_is_honest_404(tmp_path: Path) -> None:
    pytest.importorskip("fastapi")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from src.gateway.console_static import mount_console

    ui2_dir = tmp_path / "ui2-workbench"
    ui2_dir.mkdir()
    (ui2_dir / "index.html").write_text("<html>ui2</html>", encoding="utf-8")
    app = FastAPI()
    mount_console(app, ui2_dir=ui2_dir)
    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.post("/console/legacy-write").status_code == 404
        assert client.get("/console/").status_code == 404
        assert client.get("/").status_code == 200


# ── 注册/反射：src 旧面引用文件精确清单，只许缩不许涨 ───────────────

_SRC_LEGACY_REFERENCE_FILES = {
    "src/common/governance_authority.py",
    "src/desktop/__init__.py",
    "src/desktop/assets/pet/README.md",
    "src/desktop/diagnostics.py",
    "src/desktop/native_window.py",
    "src/desktop/repair.py",
    "src/gateway/console_static.py",
    "src/gateway/contract.py",
    "src/gateway/idle_lock.py",
    "src/gateway/main.py",
    "src/gateway/owner_entries.py",
    "src/gateway/view_as.py",
    "src/observability/boot_report.py",
    "src/selfupgrade/gates.py",
    "src/selfupgrade/manifest.py",
    "src/upgrade/backups.py",
    "src/upgrade/console_contract.py",
    "src/upgrade/errors.py",
    "src/upgrade/manager.py",
    "src/upgrade/startup_probe.py",
}


def test_src_legacy_reference_surface_only_shrinks() -> None:
    """src 内含 console-src|console/ 的文件集不得超出登记清单。

    ops-console/ 一类连字符前缀名不是旧 console 面，正则以
    非词/非连字符前界区分，SBOM 登记的 ops-console 调用方
    不算回指旧包。

    清单为本片迁移后实测集（egress/staging 已迁出）；新增回指即红，
    删除批逐个清零时同步缩清单。git 不可用时如实 skip，不假绿。
    """
    proc = subprocess.run(
        ["git", "grep", "-l", "-E",
         r"console-src|(^|[^A-Za-z0-9_-])console/", "--", "src"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if proc.returncode not in (0, 1):
        pytest.skip(f"git grep 不可用：{proc.stderr.strip()}")
    found = {line.strip() for line in proc.stdout.splitlines() if line.strip()}
    assert found, "src 引用面为空——sparse/扫描失效不得假绿"
    extra = found - _SRC_LEGACY_REFERENCE_FILES
    assert not extra, f"src 新增旧面引用（先登记处置再入）：{sorted(extra)}"


def test_env_reference_surface_only_shrinks() -> None:
    """两 env 名引用文件数只许缩：删树批（2026-12-24）后上限 19
    （docs 历史 + 旧安装兼容清理/报告面 + 本守卫针）。"""
    proc = subprocess.run(
        ["git", "grep", "-l", "-E",
         r"JARVIS_CONSOLE_DIST|JARVIS_DEFAULT_ENTRY"],
        cwd=ROOT, capture_output=True, text=True,
    )
    if proc.returncode not in (0, 1):
        pytest.skip(f"git grep 不可用：{proc.stderr.strip()}")
    files = [
        line.strip() for line in proc.stdout.splitlines()
        if line.strip() and not line.strip().startswith(("console/", "console-src/"))
        and line.strip() != "scripts/verify_deployment_gate_vars.py"
    ]
    assert files, "env 引用面为空——扫描失效不得假绿"
    assert len(files) <= 19, f"env 引用面回涨：{len(files)} {sorted(files)}"
    # 部署/启动面不得再出现（docs 历史与删除批面除外）。
    # launch/smoke 保留清残留 env 的代码（提及针名但不指旧包，
    # 由 test_launchers_and_smoke_do_not_pin_legacy_console 钉住）。
    for rel in (
        "docker-compose.prod.yml",
        "scripts/build_cloud_bundle.py",
        ".env.example",
        # ci-be: verify_deployment_gate_vars 须分类 JARVIS_CONSOLE_DIST/
        # DEFAULT_ENTRY（部署门），提及针名是守卫本身，非部署面引用。
    ):
        assert rel not in files, rel
