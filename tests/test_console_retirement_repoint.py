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
    # 第三十一批步3 原子批：旧 console 项已五处同步移除。
    assert "console/index.html" not in entries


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


def test_legacy_console_prefix_hits_are_counted(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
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
    observation = legacy_console_observation(app)
    assert isinstance(observation["observation_started_at"], float)
    assert observation["prefix_hits"] == 2
    assert observation["root_fallback_hits"] == 0
    assert observation["total_hits"] == 2
    assert observation["default_entry"] == "ui2"
    assert observation["configured_entry"] == "ui2"
    assert observation["rollback_env_configured"] is False
    assert observation["legacy_bundle_present"] is True
    assert observation["console_dist_configured"] is False
    assert observation["deletion_gate"]["status"] == "blocked_hits"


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


def test_rollback_env_removed_deep_link_serves_ui2(
    tmp_path: Path, monkeypatch
) -> None:
    """patch-zero s1：回滚 env 已移除，深链恒 ui2 外壳。

    残留 JARVIS_DEFAULT_ENTRY=console 只进观察
    rollback_env_configured，绝不把根切回旧 console。
    """
    monkeypatch.setenv("JARVIS_DEFAULT_ENTRY", "console")
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/some/deep/route").status_code == 200
    observation = legacy_console_observation(app)
    assert observation["prefix_hits"] == 0
    assert observation["root_fallback_hits"] == 0
    assert observation["default_entry"] == "ui2"
    assert observation["configured_entry"] == "ui2"
    assert observation["rollback_env_configured"] is True


def test_rollback_env_residual_visible_when_legacy_missing(
    tmp_path: Path, monkeypatch
) -> None:
    """残留回滚 env + 旧包缺失：入口 ui2，残留部署仍可见。

    回滚 env 已移除不生效；使用面清零看 rollback_env_configured，
    只看 default_entry 会把仍设该 env 的部署误读为已清零。
    """
    monkeypatch.setenv("JARVIS_DEFAULT_ENTRY", "console")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=tmp_path / "missing", ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        # 旧包缺失时 /console/* 诚实 404 且仍计数。
        assert client.get("/console/").status_code == 404
    observation = legacy_console_observation(app)
    assert observation["prefix_hits"] == 1
    assert observation["root_fallback_hits"] == 0
    assert observation["default_entry"] == "ui2"
    assert observation["configured_entry"] == "ui2"
    assert observation["rollback_env_configured"] is True


def test_observation_initialized_without_any_bundle(
    tmp_path: Path, monkeypatch
) -> None:
    """双包缺失也初始化观察：未观察与观察归零必须可区分。"""
    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    app = FastAPI()
    mount_console(
        app, dist=tmp_path / "missing", ui2_dir=tmp_path / "also-missing"
    )
    observation = legacy_console_observation(app)
    assert isinstance(observation["observation_started_at"], float)
    assert observation["prefix_hits"] == 0
    assert observation["root_fallback_hits"] == 0
    assert observation["total_hits"] == 0
    assert observation["default_entry"] is None
    assert observation["configured_entry"] == "ui2"
    assert observation["legacy_bundle_present"] is False
    assert observation["console_dist_configured"] is False
    # 离线未知不算零：双包缺失的双归零不是可删证据。
    assert observation["offline_unknown"] is True
    assert observation["deletion_gate"]["ready"] is False
    assert observation["deletion_gate"]["status"] == "unknown_offline"
    with TestClient(app) as client:
        assert client.get("/console/").status_code == 404
    assert legacy_console_observation(app)["prefix_hits"] == 1


def test_observation_records_bundle_presence_and_dist_config(
    tmp_path: Path, monkeypatch
) -> None:
    """第九批片B 步2 盲区：双归零须能区分旧包在位与缺失。

    旧包缺失时根回落不可能发生，双归零不证明无人依赖旧入口；
    JARVIS_CONSOLE_DIST 显式配置面此前观察读数完全看不见，删除批
    清配置时无从核销仍在显式指向旧包的部署。
    """
    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    monkeypatch.setenv("JARVIS_CONSOLE_DIST", str(tmp_path / "elsewhere"))
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=tmp_path / "missing", ui2_dir=ui2_dir)
    observation = legacy_console_observation(app)
    assert observation["legacy_bundle_present"] is False
    assert observation["console_dist_configured"] is True
    assert observation["prefix_hits"] == 0
    assert observation["root_fallback_hits"] == 0


def test_step3_packaging_required_entries_stay_in_sync() -> None:
    """步3 打包同步守卫：必备清单原子批已执行（第三十一批）。

    diagnostics / Install-Jarvis.ps1 / NSI / ISS / stage_payload
    五处必备清单已原子去 console 项（17→16），ui2 为唯一前端
    必备；任一处回潮 console 必备项即红。NSI 旧目录沿用/卸载
    守卫改 ui2 或旧 console 任一标志（外部兼容识别保留）。
    """
    root = Path(__file__).resolve().parents[1]
    entries = [rel for rel, _kind in diagnostics._INSTALLED_REQUIRED_ENTRIES]
    assert "ui2-workbench/index.html" in entries
    assert "console/index.html" not in entries
    install_entries = [rel for rel, _k in diagnostics._INSTALL_REQUIRED_ENTRIES]
    assert len(install_entries) == 25  # ci-i +dual-engine/restic/agent-desktop/activepieces required
    assert "console/index.html" not in install_entries
    for rel in (
        "Install-Jarvis.ps1",
        "installer/jarvis-setup.nsi",
        "packaging/stage_payload.py",
        "packaging/build_release.py",
    ):
        text = (root / rel).read_text(encoding="utf-8", errors="ignore")
        assert "ui2-workbench/index.html" in text, rel
        assert '"console/index.html"' not in text, rel
    nsi = (root / "installer/jarvis-setup.nsi").read_text(encoding="utf-8")
    assert '${OrIf} ${FileExists} "$R0\\console\\index.html"' in nsi
    assert 'IfFileExists "$INSTDIR\\ui2-workbench\\index.html" uninstall_frontend_ok' in nsi
    iss = (root / "installer/jarvis.iss").read_text(encoding="utf-8")
    assert "SetArrayLength(RequiredFiles, 25);" in iss
    assert "'console\\index.html'" not in iss
    # 第九批片B：ui2 静态树随镜像。分片C：Node 构建阶段整删，
    # 构建面脱离旧 console 源码树，旧 dist 只作回滚随包；删树批
    # 同批移除 console COPY 并更新本守卫。
    dockerfile = (root / "Dockerfile").read_text(
        encoding="utf-8", errors="ignore"
    )
    assert "COPY --chown=app:app ui2-workbench/ ./ui2-workbench/" in dockerfile
    assert "COPY --chown=app:app console/ ./console/" in dockerfile
    assert "console-src" not in dockerfile
    assert "COPY --from=console" not in dockerfile
    # 第十三批片B 真缺口：一键启动器 start-jarvis.bat（桌面快捷方式
    # 目标、便携包根文件）此前两处硬要求 console\index.html，不在
    # 四处必备清单守卫内——步1 console/ 删除落定后，ui2 齐全的包
    # 也会被启动器挡下。现改要求 ui2-workbench\index.html（随包
    # 必备项），旧包只作回滚不再是启动前置。文件为 GBK+CRLF。
    launcher = (root / "start-jarvis.bat").read_bytes().decode("gbk")
    assert launcher.count('if not exist "ui2-workbench\\index.html"') == 2
    assert 'if not exist "console\\index.html"' not in launcher
    # 第十四批片B 真缺口：源码一键启动链（README 最简办法 / Makefile
    # LAUNCHER）此前双重硬门旧 console 且不在守卫内——
    # start-jarvis-gateway.bat 步3 要求不存在的
    # 已删除的 os 世代 console dist 路径并试图在不存在目录构建，
    # 必挡启动（.sh 等价物无此门）；scripts/start_jarvis.py 单端口
    # 模式硬要求 console/index.html，步1 删除落定后 ui2 齐全也 FAIL。
    # 现 bat 死构建门整删（--vite 由 start_jarvis.py 自查），单端口
    # 改 ui2-workbench 在位即放行、双缺才 FAIL，旧包只作回滚。
    gateway_bat = (root / "start-jarvis-gateway.bat").read_bytes().decode(
        "utf-8"
    )
    assert "apps\\console" not in gateway_bat
    assert "scripts\\start_jarvis.py" in gateway_bat
    start_jarvis = (root / "scripts" / "start_jarvis.py").read_text(
        encoding="utf-8"
    )
    assert 'UI2_WORKBENCH_DIR = ROOT / "ui2-workbench"' in start_jarvis
    assert "if dist is None and not ui2_present:" in start_jarvis
    # 第十五批片B 真缺口：发布预检 gate_frontend 此前只硬要求旧
    # console（缺 console/index.html 或 assets 无 .js 即 FAIL），
    # 步1 删除落定后 ui2 齐全的树也被挡打包；NSIS fixture 必备
    # 清单（build_release）声称与 NSI 装后核对块一致却漏
    # ui2-workbench/index.html（NSI 实查该项）。现预检改 ui2 为
    # 唯一硬门、旧包只标注在位与否，fixture 清单补 ui2 项；
    # 两面均不在四处必备清单守卫内，本守卫锁之。
    preflight = (root / "scripts" / "release" / "preflight.py").read_text(
        encoding="utf-8"
    )
    assert 'ui2 = repo / "ui2-workbench"' in preflight
    assert "缺少 console/index.html" not in preflight
    build_release = (root / "packaging" / "build_release.py").read_text(
        encoding="utf-8"
    )
    assert '"ui2-workbench/index.html",' in build_release
    assert '"console/index.html",' not in build_release
    # 第十六批片B 真缺口：品牌门 brand_guard 的 PAYLOAD_SURFACES
    # 此前只硬要求旧 console 三件（index/manifest/sw），ui2 三件
    # 不在固定核对面、REPO_SCAN_DIRS 只扫 console-src 不扫
    # ui2-clean/frontend 作者源——步1 删除落定后 ui2 齐全的
    # payload 也被品牌门挡，且 ui2 作者源禁词无人扫。现 ui2 三件
    # 为必备固定面、console 三件降为在位才查（lockup 照查）、
    # 仓库扫描补 ui2-clean+frontend。本守卫锁之。
    brand_guard = (root / "packaging" / "brand_guard.py").read_text(
        encoding="utf-8"
    )
    assert '"ui2-workbench/index.html",' in brand_guard
    assert '"ui2-workbench/manifest.webmanifest",' in brand_guard
    assert '"ui2-workbench/sw.js",' in brand_guard
    assert "LEGACY_PAYLOAD_SURFACES" in brand_guard
    assert '"ui2-clean",' in brand_guard
    assert '"frontend",' in brand_guard
    # 第十七批片B 真缺口：发布核验门两面此前不在守卫内——
    # package-frozen.ps1（release-pipeline 唯一对外命令复用）前端
    # 新鲜度门只硬要求 console\index.html、ui2 不在门内，步1 删除
    # 落定后 ui2 齐全也 FAIL 发布；installed_copy_drift.py 前端
    # 同源只比 console/assets，ui2 入口从不比对且步1 后恒报 diff。
    # 现 ui2 为硬门/必比，旧包在位才查、缺席只标注。
    package_frozen = (
        root / "scripts" / "release" / "package-frozen.ps1"
    ).read_bytes().decode("utf-8-sig")
    assert '$ui2Index = Join-Path $RepoRoot "ui2-workbench\\index.html"' in (
        package_frozen
    )
    assert "缺少 $consoleIndex" not in package_frozen
    drift = (
        root / "scripts" / "acceptance" / "installed_copy_drift.py"
    ).read_text(encoding="utf-8")
    assert 'UI2_INDEX = "ui2-workbench/index.html"' in drift
    assert "两侧都没有前端构建产物" not in drift
    # 第十八批片B 真缺口：单端口发布包构建 build_cloud_bundle 此前
    # 只带旧 console、硬要求 console/index.html、ui2-workbench 不入
    # 包——包内根入口只能回落旧包、/ui2 不挂载，便携包根
    # start-jarvis.bat（第十三批已改要求 ui2 入口）被自家包挡启动，
    # 步1 删除落定后 ui2 齐全也构建 FAIL。现 ui2 为硬门并入包，
    # 旧包在位才带（回滚面）、缺席只标注。
    cloud_bundle = (root / "scripts" / "build_cloud_bundle.py").read_text(
        encoding="utf-8"
    )
    assert 'UI2_WORKBENCH_SRC = REPO_ROOT / "ui2-workbench"' in cloud_bundle
    assert "_frontend_gate_error" in cloud_bundle
    assert "驾驶舱构建产物缺失" not in cloud_bundle
    # 第十九批片B 真缺口：桌面一键诊断静态资源面此前只查旧
    # console——_collect_static_assets 只读 console/index.html 引用、
    # _collect_startup_check 只看 console_index 并建议补齐 console
    # 目录/npm run build。步1 删除落定后 ui2 齐全的安装被误报白屏，
    # ui2 缺失而旧包在位时反报齐全漏报真白屏。现 ui2 为必查主面、
    # 旧包在位才查（残缺仍报）、缺席只标注；四处必备清单条目不变。
    diag = (root / "src" / "desktop" / "diagnostics.py").read_text(
        encoding="utf-8"
    )
    assert 'def _ui2_dir(base: Path) -> Path:' in diag
    assert '_surface_assets(_ui2_dir(base), "ui2-workbench")' in diag
    assert "补齐 console 目录" not in diag
    assert "console 目录下执行 npm run build" not in diag
    # 第二十批片B 真缺口：前端护栏 check_frontend_guardrails 是
    # build_release 发布硬门（all 非零即停），五项全只查旧
    # console、ui2 不在门内——步1 删除落定后 ui2 齐全也 FAIL，
    # reachability 甚至抛 FileNotFoundError。现 ui2 必查入 all，
    # 旧包五项在位才查（残缺照报）、缺席只标注跳过，显式点名
    # legacy 子项仍照查。
    guardrails = (
        root / "scripts" / "check_frontend_guardrails.py"
    ).read_text(encoding="utf-8")
    assert 'UI2_WORKBENCH = ROOT / "ui2-workbench"' in guardrails
    assert "def check_ui2(" in guardrails
    assert "def _legacy_present(" in guardrails
    assert 'names = ["ui2"]' in guardrails
    # 第二十一批片B 真缺口：CI 可读性诊断门 audit_console_readability
    # ui2 已必查，但旧 console 亦硬要求——run() 先读 console-src
    # registry（缺失 SystemExit）、每形态 boot_console 未就绪即
    # FAIL。步1/8 删除落定后 ui2 齐全也红，甚至查 ui2 前先死。
    # 现旧包在位才查（console/console-next/CONSOLE_DIST/显式
    # AUDIT_CONSOLE_BASE 任一在位，残缺照报），缺席只标注跳过。
    audit = (
        root / "scripts" / "ops" / "audit_console_readability.py"
    ).read_text(encoding="utf-8")
    assert "def legacy_console_present(" in audit
    assert "keys = page_keys() if legacy else []" in audit
    assert "旧 console 不在位，跳过" in audit
    # 第二十二批片B 真缺口：冻结发布硬门 freeze_checks
    # frontend-source（package-frozen.ps1 两处 Invoke-PyGate）此前
    # 硬要求 console-src 目录且指纹基线只覆盖旧源码，ui2 作者源
    # 不在基线内——步8 删树后 ui2 齐全也挡发布、ui2 漂移无人门。
    # 现 ui2 作者源必查指纹入基线，旧 console-src 在位才查
    # （残缺照报）、缺席只标注跳过。
    freeze = (
        root / "scripts" / "release" / "freeze_checks.py"
    ).read_text(encoding="utf-8")
    assert 'UI2_SOURCE_DIRS: Tuple[str, ...] = ("ui2-clean", "frontend/src")' in freeze
    assert "def ui2_source_state(" in freeze
    assert "旧 console-src 缺席（回滚面已退役），跳过旧源码基线比对" in freeze
    assert "找不到驾驶舱目录" not in freeze
    # 第二十三批片B 真缺口：桌面一键修复静态资源面此前只查旧
    # console——asset_state 只读 console/index.html 引用、
    # repair_static_assets 只从 payload console 重新展开。步1
    # 删除落定后 ui2 齐全的安装被误报缺 index 并试图复活旧树，
    # ui2 缺失而旧包在位时反报齐全。现 ui2 必查必补、旧包在位
    # 才查才补、缺席只标注不复活。
    repair_src = (root / "src" / "desktop" / "repair.py").read_text(
        encoding="utf-8"
    )
    assert "def ui2_dir_default() -> Path:" in repair_src
    assert '_surface_state(ui2_dist, "ui2-workbench")' in repair_src
    assert "legacy_present = console_dir is not None or legacy_dist.is_dir()" in (
        repair_src
    )


def test_step3_diagnostics_gates_ui2_not_legacy(
    tmp_path: Path, monkeypatch
) -> None:
    """第十九批片B：诊断静态面 ui2 必查、旧包缺席不误报。"""
    monkeypatch.delenv("JARVIS_CONSOLE_DIST", raising=False)
    monkeypatch.delenv("JARVIS_UI2_DIR", raising=False)

    def build(base: Path, *, ui2: bool, legacy: bool, broken: bool = False):
        if ui2:
            _write_index(base, "ui2-workbench/index.html")
        if legacy:
            index = _write_index(base, "console/index.html")
            index.write_text(
                '<script src="/assets/main.js"></script>', encoding="utf-8"
            )
            if not broken:
                asset = base / "console" / "assets" / "main.js"
                asset.parent.mkdir(parents=True, exist_ok=True)
                asset.write_text("x", encoding="utf-8")
        return diagnostics._collect_static_assets(base, {})

    # 步1 落定态：ui2 齐全、旧包缺席 -> 齐全，只标注不在位。
    payload = build(tmp_path / "a", ui2=True, legacy=False)
    assert payload["complete"] is True and payload["missing"] == []
    assert payload["legacy_console"]["present"] is False
    # ui2 缺失、旧包齐全 -> 不许旧包顶替，报 ui2 入口缺失。
    payload = build(tmp_path / "b", ui2=False, legacy=True)
    assert payload["complete"] is False
    assert payload["missing"] == ["ui2-workbench/index.html"]
    # 双齐全 -> 齐全；旧包在位残缺 -> 仍报（回滚面不放松）。
    assert build(tmp_path / "c", ui2=True, legacy=True)["complete"] is True
    payload = build(tmp_path / "d", ui2=True, legacy=True, broken=True)
    assert payload["complete"] is False
    assert payload["missing"] == ["console/assets/main.js"]
    # 启动自检同口径：ui2 在位不给补装动作，缺失才给。
    base = tmp_path / "a"
    check = diagnostics._collect_startup_check(
        base / "data", base / "logs", base, 65530
    )
    assert check["ui2_index"] is True and check["console_index"] is False
    assert not any("ui2-workbench 目录" in a for a in check["actions"])



def test_step3_repair_gates_ui2_not_legacy(tmp_path: Path, monkeypatch) -> None:
    """第二十三批片B：修复静态面 ui2 必查必补、旧包缺席不复活。"""
    from src.desktop import repair

    monkeypatch.delenv("JARVIS_CONSOLE_DIST", raising=False)
    monkeypatch.delenv("JARVIS_UI2_DIR", raising=False)

    def build(base: Path, *, ui2: bool, legacy: bool, broken: bool = False):
        if ui2:
            _write_index(base, "ui2-workbench/index.html")
        if legacy:
            index = _write_index(base, "console/index.html")
            index.write_text(
                '<script src="./assets/main.js"></script>', encoding="utf-8"
            )
            if not broken:
                asset = base / "console" / "assets" / "main.js"
                asset.parent.mkdir(parents=True, exist_ok=True)
                asset.write_text("x", encoding="utf-8")
        return base

    # 步1 落定态：ui2 齐全、旧包缺席 -> 齐全，修复不动且不复活旧树。
    base = build(tmp_path / "a", ui2=True, legacy=False)
    monkeypatch.setattr(repair, "REPO_ROOT", base)
    state = repair.asset_state()
    assert state["missing"] == [] and state["index_present"] is True
    assert state["legacy_console"]["present"] is False
    result = repair.repair_static_assets(
        sources=[], ui2_sources=[], log_dir=tmp_path / "logs"
    )
    assert result["ok"] is True and result["changed"] is False
    assert not (base / "console").exists()
    monkeypatch.undo()
    monkeypatch.delenv("JARVIS_CONSOLE_DIST", raising=False)
    monkeypatch.delenv("JARVIS_UI2_DIR", raising=False)

    # ui2 缺失、旧包齐全 -> 不许旧包顶替；给 ui2 来源可补齐。
    base = build(tmp_path / "b", ui2=False, legacy=True)
    state = repair.asset_state(base / "console", base / "ui2-workbench")
    assert state["missing"] == ["ui2-workbench/index.html"]
    ui2_source = tmp_path / "b-ui2-source"
    _write_index(ui2_source, "index.html")
    result = repair.repair_static_assets(
        console_dir=base / "console",
        ui2_dir=base / "ui2-workbench",
        sources=[],
        ui2_sources=[ui2_source],
        log_dir=tmp_path / "logs",
    )
    assert result["ok"] is True
    assert (base / "ui2-workbench" / "index.html").is_file()

    # 双齐全 -> 齐全；旧包在位残缺 -> 仍报且可补（回滚面不放松）。
    base = build(tmp_path / "c", ui2=True, legacy=True)
    assert repair.asset_state(base / "console", base / "ui2-workbench")[
        "missing"
    ] == []
    base = build(tmp_path / "d", ui2=True, legacy=True, broken=True)
    state = repair.asset_state(base / "console", base / "ui2-workbench")
    assert state["missing"] == ["console/assets/main.js"]
    legacy_source = tmp_path / "d-legacy-source"
    index = _write_index(legacy_source, "index.html")
    index.write_text('<script src="./assets/main.js"></script>', encoding="utf-8")
    asset = legacy_source / "assets" / "main.js"
    asset.parent.mkdir(parents=True, exist_ok=True)
    asset.write_text("x", encoding="utf-8")
    result = repair.repair_static_assets(
        console_dir=base / "console",
        ui2_dir=base / "ui2-workbench",
        sources=[legacy_source],
        ui2_sources=[],
        log_dir=tmp_path / "logs",
    )
    assert result["ok"] is True
    assert (base / "console" / "assets" / "main.js").is_file()


def test_step3_frontend_guardrails_gate_ui2_not_legacy(
    tmp_path: Path, monkeypatch
) -> None:
    """第二十批片B：护栏 all ui2 必查、旧包缺席不挡、残缺照报。"""
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "check_frontend_guardrails",
        root / "scripts" / "check_frontend_guardrails.py",
    )
    assert spec is not None and spec.loader is not None
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)

    def build(base: Path, *, ui2: bool, legacy: str) -> None:
        if ui2:
            ui2_dir = base / "ui2-workbench"
            ui2_dir.mkdir(parents=True)
            (ui2_dir / "index.html").write_text(
                '<link rel="manifest" href="manifest.webmanifest">',
                encoding="utf-8",
            )
            (ui2_dir / "manifest.webmanifest").write_text(
                "{}", encoding="utf-8"
            )
        if legacy == "broken":
            legacy_dir = base / "console"
            legacy_dir.mkdir(parents=True)
            (legacy_dir / "stray.txt").write_text("x", encoding="utf-8")
        monkeypatch.setattr(guard, "UI2_WORKBENCH", base / "ui2-workbench")
        monkeypatch.setattr(guard, "CONSOLE", base / "console")

    # 步1 落定态：ui2 齐全、旧包缺席 -> all 过（修前 FAIL+崩）。
    build(tmp_path / "a", ui2=True, legacy="absent")
    assert guard.main(["all", "--strict"]) == 0
    # ui2 缺失 -> all 败，旧包在不在都一样（不许旧包顶替）。
    build(tmp_path / "b", ui2=False, legacy="absent")
    assert guard.main(["all"]) == 1
    assert guard.check_ui2(tmp_path / "b" / "ui2-workbench")
    # 旧包在位残缺 -> 五项照查照报，不因 ui2 齐全放行。
    build(tmp_path / "c", ui2=True, legacy="broken")
    assert guard._legacy_present() is True
    assert guard.main(["all"]) == 1
    # 显式点名 legacy 子项仍照查（缺席也报，不静默跳过）。
    build(tmp_path / "d", ui2=True, legacy="absent")
    assert guard.main(["canon"]) == 1


def test_step3_readability_audit_gates_ui2_not_legacy(
    tmp_path: Path,
) -> None:
    """第二十一批片B：可读性审计旧包在位才查、缺席不挡 ui2。"""
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "audit_console_readability",
        root / "scripts" / "ops" / "audit_console_readability.py",
    )
    assert spec is not None and spec.loader is not None
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)

    def build(base: Path, rel: str | None) -> Path:
        base.mkdir(parents=True)
        if rel:
            target = base / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x", encoding="utf-8")
        return base

    # 步1/8 落定态：旧包全缺席 -> 不在位，表面二跳过（修前
    # page_keys 先 SystemExit，ui2 根本查不到）。
    absent = build(tmp_path / "a", None)
    assert audit.legacy_console_present(absent, {}) is False
    # 旧包在位（哪怕残缺只有杂文件）-> 在位照查不弱化。
    broken = build(tmp_path / "b", "console/stray.txt")
    assert audit.legacy_console_present(broken, {}) is True
    # CI 以 console-next 供旧包 -> 在位，不丢覆盖。
    ci = build(tmp_path / "c", "console-next/index.html")
    assert audit.legacy_console_present(ci, {}) is True
    # CONSOLE_DIST 指向在位目录 / 显式审远端旧包 -> 在位；
    # 指向空目录不算在位。
    dist = build(tmp_path / "d", "dist/index.html")
    assert audit.legacy_console_present(
        absent, {"JARVIS_CONSOLE_DIST": str(dist / "dist")}
    ) is True
    empty = build(tmp_path / "e", None)
    assert audit.legacy_console_present(
        absent, {"JARVIS_CONSOLE_DIST": str(empty)}
    ) is False
    assert audit.legacy_console_present(
        absent, {"JARVIS_AUDIT_CONSOLE_BASE": "http://x/console/"}
    ) is True


def test_step3_freeze_frontend_source_gates_ui2_not_legacy(
    tmp_path: Path, monkeypatch
) -> None:
    """第二十二批片B：冻结前端源码门 ui2 必查、旧 console-src 在位才查。"""
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "freeze_checks",
        root / "scripts" / "release" / "freeze_checks.py",
    )
    assert spec is not None and spec.loader is not None
    freeze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(freeze)
    baseline = tmp_path / "baseline.json"
    monkeypatch.setenv("JARVIS_FREEZE_BASELINE", str(baseline))

    def build(base: Path, *, ui2: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2:
            _write_index(base, "ui2-clean/index.html")
            _write_index(base, "frontend/src/workbench/x.tsx")
        if legacy is not None:
            target = base / legacy
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x", encoding="utf-8")
        return base

    # 步8 落定态：旧 console-src 全缺席、ui2 齐全 -> 放行并可采集
    # ui2 基线（修前硬失败 exit2，ui2 根本不入基线）。
    absent = build(tmp_path / "a", ui2=True, legacy=None)
    assert freeze.check_frontend_source(absent, None, capture=True) == 0
    captured = json.loads(baseline.read_text(encoding="utf-8"))
    assert captured["ui2_source_fingerprint"]
    assert captured["ui2_file_count"] == 2
    assert freeze.check_frontend_source(absent, None, capture=False) == 0
    # ui2 作者源漂移 -> 基线比对硬失败，不许旧包缺席掩盖。
    _write_index(absent, "ui2-clean/extra.html")
    assert freeze.check_frontend_source(absent, None, capture=False) == 2
    # ui2 缺席、旧包在位 -> 硬失败（不许拿旧 console 顶替权威）。
    legacy_only = build(tmp_path / "b", ui2=False, legacy="console-src/src/App.tsx")
    assert freeze.check_frontend_source(legacy_only, None, capture=False) == 2
    # 旧包在位但残缺（目录在、无源码文件）-> 照报不弱化。
    broken = build(tmp_path / "c", ui2=True, legacy="console-src/stray.txt")
    assert freeze.check_frontend_source(broken, None, capture=False) == 2
    # 双在位：旧基线指纹比对不变（基线旧指纹不符即失败）。
    both = build(tmp_path / "d", ui2=True, legacy="console-src/src/App.tsx")
    stale = dict(captured, source_fingerprint="0" * 64)
    baseline.write_text(json.dumps(stale), encoding="utf-8")
    assert freeze.check_frontend_source(both, None, capture=False) == 2


def test_step3_cloud_bundle_gates_ui2_not_legacy(tmp_path: Path) -> None:
    """第十八批片B：发布包构建 ui2 硬门、旧包缺席不挡。"""
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "build_cloud_bundle",
        root / "scripts" / "build_cloud_bundle.py",
    )
    assert spec is not None and spec.loader is not None
    bundle = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bundle)

    assert bundle.UI2_WORKBENCH_REL == Path("ui2-workbench")
    # ui2 在位（旧包在不在都一样）：放行。
    ui2 = tmp_path / "ui2-workbench"
    ui2.mkdir()
    (ui2 / "index.html").write_text("<html></html>", encoding="utf-8")
    assert bundle._frontend_gate_error(ui2) is None
    # ui2 缺席：硬门报错（不许拿旧 console 顶替唯一权威）。
    assert bundle._frontend_gate_error(tmp_path / "missing") is not None
    empty = tmp_path / "empty"
    empty.mkdir()
    assert bundle._frontend_gate_error(empty) is not None


def test_step3_installed_copy_drift_gates_ui2_not_legacy(
    tmp_path: Path,
) -> None:
    """第十七批片B：同源检查 ui2 必比、旧包两侧缺席不计差异。"""
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "installed_copy_drift",
        root / "scripts" / "acceptance" / "installed_copy_drift.py",
    )
    assert spec is not None and spec.loader is not None
    drift = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(drift)

    source = tmp_path / "source"
    install = tmp_path / "install"
    for base in (source, install):
        (base / "src" / "desktop").mkdir(parents=True)
        (base / "scripts").mkdir(parents=True)
        for rel in drift.SCRIPT_FILES:
            (base / rel).write_text("same", encoding="utf-8")
    _write_index(source, "ui2-workbench/index.html")
    _write_index(install, "ui2-workbench/index.html")
    # 旧包两侧缺席（步1 落定态）：无 legacy 行、全 ok。
    rows = drift._check(source, install)
    assert all(row["status"] == "ok" for row in rows), rows
    assert not any(
        row["target"].startswith("console/") for row in rows
    ), rows
    # 装旧 ui2：必报 diff，不被旧包同源掩盖。
    (install / "ui2-workbench" / "index.html").write_text(
        "<html>old</html>", encoding="utf-8"
    )
    rows = drift._check(source, install)
    ui2_rows = [
        row for row in rows if row["target"] == "ui2-workbench/index.html"
    ]
    assert ui2_rows and ui2_rows[0]["status"] == "diff", rows
    # 旧包仅一侧在位：仍报 diff（回滚面同源不放松）。
    _write_index(install, "ui2-workbench/index.html")
    legacy = install / "console" / "assets"
    legacy.mkdir(parents=True)
    (legacy / "index-abc.js").write_text("x", encoding="utf-8")
    rows = drift._check(source, install)
    legacy_rows = [
        row for row in rows if row["target"].startswith("console/")
    ]
    assert legacy_rows and legacy_rows[0]["status"] == "diff", rows


def test_step3_a11y_contrast_gates_ui2_not_legacy(tmp_path: Path) -> None:
    """第二十四批片B：WCAG 对比度门 ui2 必查、旧 console 在位才查。

    修前门只解析旧三面（tokens/classic/future），ui2 主面调色板
    不在门内，且步1/8 删除落定后 ui2 齐全也 FileNotFound 红。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "a11y_contrast", root / "scripts" / "a11y_contrast.py"
    )
    assert spec is not None and spec.loader is not None
    a11y = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a11y)
    ui2_html = (root / "ui2-clean" / "index.html").read_text(
        encoding="utf-8")

    def build(base: Path, *, ui2: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2:
            target = base / "ui2-clean" / "index.html"
            target.parent.mkdir(parents=True)
            target.write_text(ui2_html, encoding="utf-8")
        if legacy is not None:
            target = base / legacy
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(":root{--x:#000000}", encoding="utf-8")
        return base

    # 步8 落定态：旧三面全缺席、ui2 齐全 -> 放行且 ui2 对全查。
    # fe26 片B 核销：深色合并（a1642a97）新增 ui2dark 必查面，
    # 守卫同步登记（面数与对数只增不减，非弱化）。
    absent = build(tmp_path / "a", ui2=True, legacy=None)
    report = a11y.check(absent)
    assert report["failures"] == []
    assert report["surfaces"] == {
        "ui2": True, "ui2dark": True,
        "tokens": False, "classic": False, "future": False}
    assert len(report["pairs"]) == 2 * len(a11y.UI2_PAIRS) >= 38
    # ui2 缺席、旧面在位 -> fail-closed，不许旧 console 顶替权威。
    legacy_only = build(
        tmp_path / "b", ui2=False,
        legacy="console-src/src/styles/tokens.css")
    with pytest.raises(SystemExit):
        a11y.check(legacy_only)
    # 旧面在位但残缺（变量块在、声明变量缺）-> 照报不弱化。
    broken = build(
        tmp_path / "c", ui2=True,
        legacy="console-src/src/styles/tokens.css")
    with pytest.raises(SystemExit):
        a11y.check(broken)
    # ui2 调色板漂移至不达标 -> 失败行报出，不被旧面缺席掩盖。
    drifted = build(tmp_path / "d", ui2=True, legacy=None)
    target = drifted / "ui2-clean" / "index.html"
    target.write_text(
        ui2_html.replace("--ink:#26231c", "--ink:#f4efe4", 1),
        encoding="utf-8")
    report = a11y.check(drifted)
    assert report["failures"], report


def test_step3_i18n_coverage_gates_ui2_not_legacy(tmp_path: Path) -> None:
    """第二十五批片B：i18n 覆盖门 ui2 必查、旧 console 在位才查。

    修前门只读旧面 jarvis-i18n.js + console-src 核心文件，ui2 主面
    不在门内，且步1/8 删除落定后 ui2 齐全也 FileNotFound 红（pytest
    门）。ui2 English 未立项：CJK 字面量只盘点登记未覆盖基线，
    不冒充已覆盖。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "i18n_coverage", root / "scripts" / "i18n_coverage.py")
    assert spec is not None and spec.loader is not None
    cov = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cov)

    def build(base: Path, *, ui2: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2:
            target = base / "ui2-clean" / "index.html"
            target.parent.mkdir(parents=True)
            target.write_text('<div>工作台</div>', encoding="utf-8")
            # ci-i: en dictionary is a required ui2 surface now.
            en = base / "frontend/src/workbench/locales/en.json"
            en.parent.mkdir(parents=True)
            en.write_text('{"工作台": "Workbench"}', encoding="utf-8")
        if legacy == "broken":
            target = base / cov.CORE_FILES[0]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('"工作台"', encoding="utf-8")
        elif legacy == "full":
            js = base / "console" / "theme" / "jarvis-i18n.js"
            js.parent.mkdir(parents=True)
            js.write_text(
                'var DICT = {\n  "工作台": "Workbench"\n  };\n'
                'var FRAGMENTS = {\n  "x": "y"\n  };\n'
                'var PATTERNS = [\n  ];\n', encoding="utf-8")
            for rel in cov.CORE_FILES:
                target = base / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('"未覆盖词"', encoding="utf-8")
        return base

    # 步8 落定态：旧面全缺席、ui2 齐全 -> 放行，盘点如实登记。
    report = cov.check(build(tmp_path / "a", ui2=True, legacy=None))
    assert report["surfaces"] == {"ui2": True, "legacy": False}
    assert report["checked_files"] == []
    assert report["ui2_cjk_literals"] >= 1
    assert report["missing_static"] == {}
    # ui2 缺席、旧面在位 -> fail-closed，不许旧 console 顶替权威。
    with pytest.raises(SystemExit):
        cov.check(build(tmp_path / "b", ui2=False, legacy="broken"))
    # 旧面在位但残缺（核心文件在、jarvis-i18n.js 缺）-> 照报。
    with pytest.raises((SystemExit, FileNotFoundError)):
        cov.check(build(tmp_path / "c", ui2=True, legacy="broken"))
    # 旧面齐全在位：未覆盖静态串照报，不被 ui2 盘点掩盖。
    report = cov.check(build(tmp_path / "d", ui2=True, legacy="full"))
    assert report["surfaces"]["legacy"] is True
    assert len(report["checked_files"]) == len(cov.CORE_FILES)
    assert report["missing_static"], report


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
    """步8 证据锁：已清零面不得回潮（删树前置证据）。

    第六批片C 首锁 ui2 作者源 + islands + 插件/集成；第八批片C
    扩至实测清零的 ui2-clean 全树、ui2-workbench 入口、frontend
    全树（构建配置含在内，node_modules/dist 为生成物除外）与
    src/twa；第九批片B 再扩 ui2-workbench 全树（sw/manifest/rig
    含在内）、src/observability 与 sidecar/src（双引擎侧车不得
    回指旧树，sparse 检出缺面时跳过该面、全量检出必查）。
    第十二批片B 再扩 sidecar 全树（不止 src）与 src/kernels、
    src/common 严格面（另锁 console_static 与两 env 名，实测清零）。
    任一回潮即红，删除批据此复扫。
    """
    root = Path(__file__).resolve().parents[1]
    needles = ("console-src", "console/theme", "console/assets",
               "console/index")
    text_suffixes = {
        ".html", ".ts", ".tsx", ".js", ".mjs", ".json", ".md",
        ".py", ".css", ".txt", ".yml", ".yaml", ".toml",
        ".webmanifest",
    }

    def _text_files(base: Path) -> list[Path]:
        if not base.is_dir():
            return []
        return sorted(
            path
            for path in base.rglob("*")
            if path.is_file()
            and path.suffix in text_suffixes
            and "node_modules" not in path.parts
            and "dist" not in path.parts
        )

    surfaces = _text_files(root / "ui2-clean")
    surfaces += _text_files(root / "frontend")
    surfaces += _text_files(root / "src" / "twa")
    surfaces += _text_files(root / "ui2-workbench")
    surfaces += _text_files(root / "src" / "observability")
    surfaces += _text_files(root / "sidecar" / "src")
    assert surfaces, "清零面为空——sparse 检出缺面时不得假绿"
    for path in surfaces:
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in needles:
            assert needle not in text, (path, needle)
    # 严格面（第十二批片B 实测清零后锁）：sidecar 全树 + 内核/公共层
    # 连旧包服务模块名与两 env 名都不得出现——双引擎与内核层回指旧树
    # 即退役引用回潮。sparse 缺面时该面为空、全量检出必查。
    strict_needles = needles + (
        "console_static",
        "JARVIS_CONSOLE_DIST",
        "JARVIS_DEFAULT_ENTRY",
    )
    strict_surfaces = _text_files(root / "sidecar")
    strict_surfaces += _text_files(root / "src" / "kernels")
    strict_surfaces += _text_files(root / "src" / "common")
    for path in strict_surfaces:
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in strict_needles:
            assert needle not in text, (path, needle)
    for base in ("src/plugins", "src/integrations"):
        for path in sorted((root / base).rglob("*.py")):
            assert "console" not in path.read_text(encoding="utf-8"), path


def test_observation_window_start_survives_remount(
    tmp_path: Path, monkeypatch
) -> None:
    """第十批片C 步2 盲区：双归零此前无观察窗起点可读。

    两计数进程内重置，刚重启一分钟的归零与观察一整月的归零读数
    相同；observation_started_at 首次挂载落定、重挂载保留原起点
    （与计数同寿命），删除门据此算观察窗长度。
    """
    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    started = legacy_console_observation(app)["observation_started_at"]
    assert isinstance(started, float) and started > 0
    with TestClient(app) as client:
        assert client.get("/console/").status_code == 200
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    observation = legacy_console_observation(app)
    assert observation["observation_started_at"] == started
    assert observation["prefix_hits"] == 1


def test_step3_deployment_config_console_pointing_is_locked() -> None:
    """步3/配置十查 tripwire：部署配置显式指旧包面锁定。

    实测（第十批片C）：根 docker-compose*.yml / Dockerfile /
    Install-Jarvis.ps1 中无人设 JARVIS_DEFAULT_ENTRY=console 回滚；
    显式 JARVIS_CONSOLE_DIST 曾只剩 docker-compose.prod.yml 一处，
    patch3 分片1 已改钉 JARVIS_UI2_DIR=/app/ui2-workbench，部署
    显式指旧包清零。新增显式指旧包或回滚配置
    即红，防删除批后部署仍指已删树。.dockerignore 不得拦
    ui2-workbench，否则第九批 Dockerfile COPY ui2 面构建即断。
    """
    root = Path(__file__).resolve().parents[1]
    deploy_files = (
        sorted(root.glob("docker-compose*.yml"))
        + sorted(root.glob("docker-compose*.yaml"))
        + [
            root / "Dockerfile",
            root / "Install-Jarvis.ps1",
            # 第十二批片B 扩面：启动器/构建入口同样不得显式指旧包
            # 或设回滚（实测清零后锁）。
            root / "Jarvis.bat",
            root / "Makefile",
        ]
    )
    assert deploy_files, "部署配置面为空——sparse 检出缺面时不得假绿"
    dist_pointing = []
    for path in deploy_files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert "JARVIS_DEFAULT_ENTRY=console" not in text, path
        assert "JARVIS_DEFAULT_ENTRY: console" not in text, path
        if "JARVIS_CONSOLE_DIST" in text:
            dist_pointing.append(path.name)
    assert dist_pointing == []  # patch3：部署显式指旧包清零
    # 第十三批片B 扩面：.env.example 模板此前不在 tripwire 内；
    # patch3 分片1 模板旧包占位已换 ui2 空占位——不得再出现
    # JARVIS_CONSOLE_DIST 行，更不得预设回滚入口。
    env_example = (root / ".env.example").read_text(
        encoding="utf-8", errors="ignore"
    )
    for line in env_example.splitlines():
        stripped = line.strip()
        assert not stripped.startswith("JARVIS_CONSOLE_DIST="), line
        if stripped.startswith("JARVIS_UI2_DIR="):
            assert stripped == "JARVIS_UI2_DIR=", line
        assert not stripped.startswith("JARVIS_DEFAULT_ENTRY="), line
    dockerignore = (root / ".dockerignore").read_text(
        encoding="utf-8", errors="ignore"
    )
    ignored = {
        line.strip().rstrip("/")
        for line in dockerignore.splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    assert "ui2-workbench" not in ignored


def test_step6_ci_console_reference_surface_does_not_grow() -> None:
    """步6 CI 引用回潮守卫：workflow 指旧树面只许缩不许涨。

    实测（第十批片C）：.github/workflows 中引 console-src 的恰
    ci.yml + first-run-e2e.yml 两件（后者仍构建旧树 promote，
    改验 ui2 跑绿为删除前置，交治理串行）。新 workflow 回指旧树
    即红；删除批改指后同批更新本守卫的期望集。第十二批片B 扩面：
    扫 .github 全树（workflows + actions、yml/yaml 两后缀），针扩
    console-next 与两 env 名——此前 composite action 或 .yaml
    workflow 回指旧树、或新设 JARVIS_CONSOLE_DIST 均漏检。
    """
    root = Path(__file__).resolve().parents[1]
    workflows = sorted(
        path
        for path in (root / ".github").rglob("*")
        if path.is_file() and path.suffix in {".yml", ".yaml"}
    )
    assert workflows, "workflow 面为空——sparse 检出缺面时不得假绿"
    needles = (
        "console-src",
        "console-next",
        "JARVIS_CONSOLE_DIST",
        "JARVIS_DEFAULT_ENTRY",
    )
    referencing = {
        path.name
        for path in workflows
        if any(
            needle in path.read_text(encoding="utf-8", errors="ignore")
            for needle in needles
        )
    }
    assert referencing == set()  # 分片C：CI 构建面脱离旧树


def test_observation_is_readable_on_loopback_startup_status(
    tmp_path: Path, monkeypatch
) -> None:
    """第十一批片C 步2 盲区：观察计数此前无生产读者。

    legacy_console_observation 只有测试与文档在读，实机双归零
    删除门无从核销。回环-only 的 /v1/startup 加法字段暴露同一
    唯一读法（不新增端点、不进公开 health 面）；命中旧前缀后
    读数必须与进程内读法逐字一致。
    """
    from src.gateway.startup import router as startup_router

    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    monkeypatch.delenv("JARVIS_STARTUP_STATUS", raising=False)
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    app.include_router(startup_router)
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/console/").status_code == 200
        body = client.get("/v1/startup").json()
    exposed = body["legacy_console_observation"]
    assert exposed == legacy_console_observation(app)
    assert exposed["prefix_hits"] == 1
    assert exposed["root_fallback_hits"] == 0
    assert exposed["legacy_bundle_present"] is True
    assert isinstance(exposed["observation_started_at"], float)
    # 第十二批片B：观察暴露不得反增退役引用面——startup 经挂载时
    # 注册的 app.state provider 读数，本模块零旧包服务模块引用
    # （第十一批直 import 使树外引用 190→191，本批收回）。
    startup_text = (
        Path(__file__).resolve().parents[1]
        / "src" / "gateway" / "startup.py"
    ).read_text(encoding="utf-8")
    assert "console_static" not in startup_text
    # 未挂载（如实 None）与已观察双归零可分，不编造零读数。
    bare = FastAPI()
    bare.include_router(startup_router)
    with TestClient(bare) as client:
        bare_body = client.get("/v1/startup").json()
    assert bare_body["legacy_console_observation"] is None



def test_step4_stampers_sign_ui2_and_mirror_legacy() -> None:
    """步4 治理裁定（接管分片 D）：签章主址 frontend-contract.json
    + 旧址过渡镜像，三处签章端（stage/build_release/make_release）
    都签 ui2 指纹；make_release 前端门 ui2 硬、旧包在位才验来源。
    单处回退旧口径（只签 console/只认旧址）即红。"""
    root = Path(__file__).resolve().parents[1]
    for rel in ("packaging/stage_payload.py", "packaging/build_release.py",
                "packaging/make_release.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert "FRONTEND_CONTRACT_RELPATH" in text, rel
        assert "ui2_files=ui2_files_under" in text, rel
    make = (root / "packaging/make_release.py").read_text(encoding="utf-8")
    assert 'rel == "ui2-workbench/index.html"' in make
    assert 'rel == "console/index.html" for rel, _path in entries' not in make
    contract = (root / "src/upgrade/console_contract.py").read_text(
        encoding="utf-8")
    assert 'FRONTEND_CONTRACT_RELPATH = "frontend-contract.json"' in contract
    assert "ui2_fingerprint" in contract


def test_step5_selfmod_surface_repointed_to_frontend() -> None:
    """步5 自改门禁已改指（分片C 裁定执行）：一期白名单指现行
    frontend 文案面、二档 tsx 关闭、命令/G6 指 frontend 构建；
    三件零旧树引用，回指即红。"""
    root = Path(__file__).resolve().parents[1]
    for rel in ("src/gateway/selfmod.py", "src/selfmod/gates.py",
                "src/selfmod/commands.py"):
        path = root / rel
        if not path.is_file():
            continue  # sparse 检出缺文件时全树 CI 覆盖
        text = path.read_text(encoding="utf-8")
        assert "console-src" not in text, rel
        assert "frontend" in text, rel


def test_step2_api_usage_snapshot_carries_legacy_console_evidence(
    tmp_path: Path, monkeypatch
) -> None:
    """第二十六批片B 步2：删除门证据统一面。

    196/legacy 调用观察在管理员 /observability/api-usage，console
    双计数此前只有回环 /v1/startup 一个读者，两面分离、核销须拼
    两处。现 api-usage 快照加法字段经 app.state provider 带同一
    唯一读法；未挂载如实 None（与双归零可分）。本模块零旧包
    服务模块引用，不增退役引用面。
    """
    from types import SimpleNamespace

    from src.gateway.observability import api_usage_observation
    from src.observability import api_usage

    monkeypatch.setattr(
        api_usage, "_STORE",
        api_usage.ApiUsageStore(str(tmp_path / "api_usage.db")))
    monkeypatch.delenv("JARVIS_DEFAULT_ENTRY", raising=False)
    console_dir = tmp_path / "console"
    _write_index(console_dir, "index.html")
    ui2_dir = tmp_path / "ui2-workbench"
    _write_index(ui2_dir, "index.html")
    app = FastAPI()
    mount_console(app, dist=console_dir, ui2_dir=ui2_dir)
    with TestClient(app) as client:
        assert client.get("/console/").status_code == 200
    snapshot = api_usage_observation(
        SimpleNamespace(app=app))  # type: ignore[arg-type]
    assert snapshot["legacy_console_observation"] == (
        legacy_console_observation(app))
    assert snapshot["legacy_console_observation"]["prefix_hits"] == 1
    assert snapshot["candidate196"]["registered_ops"] == 0
    # 未挂载：如实 None，不编造双归零。
    bare = FastAPI()
    bare_snapshot = api_usage_observation(
        SimpleNamespace(app=bare))  # type: ignore[arg-type]
    assert bare_snapshot["legacy_console_observation"] is None
    observability_text = (
        Path(__file__).resolve().parents[1]
        / "src" / "gateway" / "observability.py"
    ).read_text(encoding="utf-8")
    assert "console_static" not in observability_text


def test_step3_docs_ui_terms_gate_ui2_not_legacy(tmp_path: Path) -> None:
    """第二十六批片B 步3：文档↔UI 名词门 ui2 必查、旧面在位才查。

    修前门只读 console-src/src（且恢复码等 3 词只在 theme 面、
    全树亦红），ui2 主面不在门内，步1/8 删除落定后 ui2 齐全也
    报目录为空。现 ui2 作者源必查 fail-closed，旧面 present-only
    （src + theme），6 个 legacy-only 词登记漂移：删树后逐词报
    文档词表须同步，不静默放行。
    """
    import importlib.util

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "check_docs_ui_terms", root / "scripts" / "check_docs_ui_terms.py")
    assert spec is not None and spec.loader is not None
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)

    ui2_terms = [t for t in gate.REQUIRED_UI_TERMS
                 if t not in gate.LEGACY_ONLY_UI_TERMS]
    assert len(ui2_terms) == 4 and len(gate.LEGACY_ONLY_UI_TERMS) == 6

    def build(base: Path, *, ui2: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2:
            target = base / "ui2-clean" / "index.html"
            target.parent.mkdir(parents=True)
            target.write_text(" ".join(ui2_terms), encoding="utf-8")
        if legacy == "broken":
            target = base / "console-src" / "src" / "App.tsx"
            target.parent.mkdir(parents=True)
            target.write_text("总览", encoding="utf-8")
        elif legacy == "full":
            target = base / "console-src" / "src" / "App.tsx"
            target.parent.mkdir(parents=True)
            target.write_text(
                " ".join(gate.REQUIRED_UI_TERMS), encoding="utf-8")
        return base

    # 步8 落定态：旧面全缺席、ui2 齐全 -> 只报 6 个登记漂移词，
    # 不报目录为空、不崩。
    failures, _union = gate.ui_term_failures(
        build(tmp_path / "a", ui2=True, legacy=None))
    assert len(failures) == 6, failures
    assert all("文档词表须同步" in f for f in failures)
    # ui2 缺席、旧面齐全 -> fail-closed，旧 console 不顶替权威。
    failures, _union = gate.ui_term_failures(
        build(tmp_path / "b", ui2=False, legacy="full"))
    assert any("ui2 作者源缺失" in f for f in failures)
    # 旧面在位但残缺 -> 照报缺词，不被 ui2 掩盖。
    failures, _union = gate.ui_term_failures(
        build(tmp_path / "c", ui2=True, legacy="broken"))
    assert len(failures) == 6, failures
    assert all("界面名词在前端找不到" in f for f in failures)
    # 双面齐全 -> 全过。
    failures, union = gate.ui_term_failures(
        build(tmp_path / "d", ui2=True, legacy="full"))
    assert failures == []
    assert all(t in union for t in gate.REQUIRED_UI_TERMS)


def test_step6_brand_gate_ui2_not_legacy(tmp_path: Path, monkeypatch) -> None:
    """第二十七批片B 步6：品牌一致性门 ui2 必查、旧面在位才查。

    修前 tests/test_brand_consistency.py 三项只读旧面
    （Workbench.tsx 锁文 / console dist 标题清单 / console-src
    手机导航）：ui2 主面品牌漂移不在门内，步1/8 删除落定后
    ui2 齐全也 FileNotFound 红。现 ui2 作者源必查 fail-closed
    （定版标题/清单名逐字钉住、中文主名在位、旧称错字不在，
    不冒充锁文字面），旧面 present-only（整面缺席跳过、残缺
    照报、在位照查）。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "test_brand_consistency",
        root / "tests" / "test_brand_consistency.py")
    assert spec is not None and spec.loader is not None
    brand = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(brand)
    lockup = brand.BRAND_LOCKUP
    zh = brand.BRAND_NAME_ZH

    def write(base: Path, rel: str, text: str) -> None:
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def build(base: Path, *, ui2: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2:
            write(base, "ui2-clean/index.html",
                  f"<title>JARVIS {zh}工作台</title>{zh}")
            write(base, "ui2-clean/manifest.webmanifest", json.dumps(
                {"name": "JARVIS 工作台", "short_name": "JARVIS"}))
        if legacy == "full":
            write(base, "console-src/src/pages/Workbench.tsx", lockup)
            write(base, "console/index.html",
                  f'<title>{lockup}</title><meta content="{zh}">')
            write(base, "console/manifest.webmanifest", json.dumps(
                {"name": lockup, "short_name": zh}))
            write(base, "console-src/src/lib/nav.ts",
                  "export const MOBILE_NAV_KEYS = [\n  'butler',\n"
                  "if (keys.length >= 7) break\nreturn keys.slice(0, 7)")
            write(base, "console-src/src/components/MobileNav.tsx",
                  "item.key === 'butler' workspaceName.name_zh")
            write(base, "console-src/src/styles.css",
                  "[data-key='butler'] {}")
        elif legacy == "broken":
            # 残缺旧面：dist 只剩 index、导航只剩 nav.ts。
            write(base, "console/index.html",
                  f'<title>{lockup}</title><meta content="{zh}">')
            write(base, "console-src/src/lib/nav.ts",
                  "export const MOBILE_NAV_KEYS = [\n  'butler',\n"
                  "if (keys.length >= 7) break\nreturn keys.slice(0, 7)")
        return base

    checks = (
        brand.test_frontend_lockup_matches_brand_json,
        brand.test_static_shells_use_the_lockup,
        brand.test_mobile_nav_points_at_butler,
    )

    # 步8 落定态：旧面全缺席、ui2 齐全 -> 三项全过。
    monkeypatch.setattr(brand, "REPO",
                        build(tmp_path / "a", ui2=True, legacy=None))
    for check in checks:
        check()
    # ui2 缺席、旧面齐全 -> 品牌两项 fail-closed，旧面不顶替；
    # 手机导航是旧面专属结构，在位照查通过。
    monkeypatch.setattr(brand, "REPO",
                        build(tmp_path / "b", ui2=False, legacy="full"))
    with pytest.raises(AssertionError, match="ui2 作者源缺失"):
        brand.test_frontend_lockup_matches_brand_json()
    with pytest.raises(AssertionError, match="ui2 作者源缺失"):
        brand.test_static_shells_use_the_lockup()
    brand.test_mobile_nav_points_at_butler()
    # 旧面残缺 -> 照报，不被 ui2 掩盖。
    monkeypatch.setattr(brand, "REPO",
                        build(tmp_path / "c", ui2=True, legacy="broken"))
    with pytest.raises(AssertionError, match="旧 console 面残缺"):
        brand.test_static_shells_use_the_lockup()
    with pytest.raises(AssertionError, match="旧 console 面残缺"):
        brand.test_mobile_nav_points_at_butler()
    # 双面齐全 -> 全过（现行树形态）。
    monkeypatch.setattr(brand, "REPO",
                        build(tmp_path / "d", ui2=True, legacy="full"))
    for check in checks:
        check()


def test_step6_copy_and_version_gates_ui2_not_legacy(tmp_path: Path) -> None:
    """第二十八批片A 步6：文案词表权威迁 frontend、版本门 ui2 必查。

    修前两门只读/先读旧面：登录文案词表唯一副本在
    console-src/src/lib/uiCopyGate.ts（无前端 import、唯一消费方为
    后端测试），版本门先读 console-src package/lock——步1/8 删除
    落定后 ui2/frontend 齐全也 FileNotFound 红（sparse 树实测复现）。
    现词表权威迁 frontend/src/lib/uiCopyGate.ts（内容逐项不变）必查
    fail-closed、旧面 present-only 镜像逐项相等；版本门 frontend
    必查、旧面 present-only（整树缺席跳过、残缺照报）。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]

    def load(name: str, rel: str):
        spec = importlib.util.spec_from_file_location(name, root / rel)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    copy_gate = load("test_login_page_copy", "tests/gateway/test_login_page_copy.py")
    version_gate = load("test_version_consistency", "tests/test_version_consistency.py")
    app_version = version_gate.APP_VERSION
    authority_text = (root / "frontend/src/lib/uiCopyGate.ts").read_text(
        encoding="utf-8")

    def write(base: Path, rel: str, text: str) -> Path:
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def pkg(version: str) -> str:
        return json.dumps({"version": version})

    def lock(version: str) -> str:
        return json.dumps({"version": version,
                           "packages": {"": {"version": version}}})

    def build(base: Path, *, frontend: bool, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if frontend:
            write(base, "frontend/src/lib/uiCopyGate.ts", authority_text)
            write(base, "frontend/package.json", pkg(app_version))
            write(base, "frontend/package-lock.json", lock(app_version))
        if legacy == "full":
            write(base, "console-src/src/lib/uiCopyGate.ts", authority_text)
            write(base, "console-src/package.json", pkg(app_version))
            write(base, "console-src/package-lock.json", lock(app_version))
        elif legacy == "broken":
            # 残缺旧面：词表镜像漂移、版本面缺 lock。
            write(base, "console-src/src/lib/uiCopyGate.ts",
                  authority_text.replace("内部服务标识", "漂移词", 1))
            write(base, "console-src/package.json", pkg(app_version))
        elif legacy == "drift":
            write(base, "console-src/src/lib/uiCopyGate.ts", authority_text)
            write(base, "console-src/package.json", pkg("0.0.1"))
            write(base, "console-src/package-lock.json", lock(app_version))
        return base

    def check_both(base: Path) -> None:
        copy_gate._check_legacy_gate_mirror(
            base / "frontend/src/lib/uiCopyGate.ts",
            base / "console-src/src/lib/uiCopyGate.ts")
        version_gate._check_frontend_package_versions(base)

    # 步8 落定态：旧面全缺席、frontend 齐全 -> 两门全过。
    check_both(build(tmp_path / "a", frontend=True, legacy=None))
    # frontend 缺席、旧面齐全 -> 两门 fail-closed，旧面不顶替。
    base_b = build(tmp_path / "b", frontend=False, legacy="full")
    with pytest.raises(AssertionError, match="ui2 文案门禁权威缺失"):
        copy_gate._check_legacy_gate_mirror(
            base_b / "frontend/src/lib/uiCopyGate.ts",
            base_b / "console-src/src/lib/uiCopyGate.ts")
    with pytest.raises(AssertionError, match="ui2 构建层版本面缺失"):
        version_gate._check_frontend_package_versions(base_b)
    # 旧面残缺/漂移 -> 照报，不被 frontend 齐全掩盖。
    base_c = build(tmp_path / "c", frontend=True, legacy="broken")
    with pytest.raises(AssertionError, match="镜像与 frontend 权威漂移"):
        copy_gate._check_legacy_gate_mirror(
            base_c / "frontend/src/lib/uiCopyGate.ts",
            base_c / "console-src/src/lib/uiCopyGate.ts")
    with pytest.raises(AssertionError, match="旧 console 面残缺"):
        version_gate._check_frontend_package_versions(base_c)
    base_e = build(tmp_path / "e", frontend=True, legacy="drift")
    with pytest.raises(AssertionError):
        version_gate._check_frontend_package_versions(base_e)
    # 双面齐全 -> 全过（现行树形态）。
    check_both(build(tmp_path / "d", frontend=True, legacy="full"))


def test_step6_provider_honesty_gate_ui2_not_legacy(tmp_path: Path) -> None:
    """第二十九批片A 步6：provider 诚实性门 ui2 必查、旧面 present-only。

    修前 TestConsoleActuallyDisplaysIt 只扫 console-src/src 且旧面
    缺席即 skip，顶层 gateway import 还让静态门收集期依赖 pycrdt：
    ui2 主面虚假宣称与 is_mock 消费不在门内，步1/8 删除落定后整类
    静默失效。现 ui2-clean 作者源 + frontend/src 必查 fail-closed
    （谎话两组 + is_mock/Mock 明示/simulated_prototype 三钉），旧面
    present-only（整面缺席跳过、残缺/含谎话照报），gateway 改惰性
    import，静态门可独立收集。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "test_provider_honesty_surface",
        root / "tests/test_provider_honesty_surface.py")
    assert spec is not None
    assert spec.loader is not None
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    check = gate._check_frontend_honesty_surface

    clean_ui2 = (
        '<script>const st=p.is_mock?{n:"Mock · 未真实连接"}:null;'
        'const s="simulated_prototype";</script>')
    clean_ts = "export const ok = true;\n"

    def write(base: Path, rel: str, text: str) -> None:
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def build(base: Path, *, ui2: str | None, legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2 is not None:
            write(base, "ui2-clean/index.html", ui2)
            write(base, "frontend/src/app.ts", clean_ts)
        if legacy == "clean":
            write(base, "console-src/src/app.ts", clean_ts)
        elif legacy == "claim":
            write(base, "console-src/src/app.ts",
                  'export const s = "可用于真实调用";\n')
        elif legacy == "empty":
            (base / "console-src/src").mkdir(parents=True)
        return base

    # 步8 落定态：旧面全缺席、ui2 齐全 -> 过（修前整类 skip）。
    check(build(tmp_path / "a", ui2=clean_ui2, legacy=None))
    # ui2 缺席、旧面齐全 -> fail-closed，旧面不顶替。
    with pytest.raises(AssertionError, match="ui2 作者源缺失"):
        check(build(tmp_path / "b", ui2=None, legacy="clean"))
    # ui2 含谎话、旧面缺席 -> 照报（修前不在门内）。
    with pytest.raises(AssertionError, match="虚假宣称"):
        check(build(tmp_path / "c",
                    ui2=clean_ui2 + "<p>协作网络</p>", legacy=None))
    # ui2 不消费/不显示诚实性面 -> 照报。
    with pytest.raises(AssertionError, match="未真消费"):
        check(build(tmp_path / "d", ui2="<html></html>", legacy=None))
    # 旧面在位含谎话 -> 照报，不被 ui2 齐全掩盖。
    with pytest.raises(AssertionError, match="虚假宣称"):
        check(build(tmp_path / "e", ui2=clean_ui2, legacy="claim"))
    # 旧面残缺（目录在无源码）-> 照报；双面齐全干净 -> 过。
    with pytest.raises(AssertionError, match="旧 console 面残缺"):
        check(build(tmp_path / "f", ui2=clean_ui2, legacy="empty"))
    check(build(tmp_path / "g", ui2=clean_ui2, legacy="clean"))


def test_step6_contracts_gate_ui2_not_legacy(tmp_path: Path) -> None:
    """第三十批片A 步6：契约漂移门 ui2 必查、旧面 present-only。

    修前只读 console-src/src/lib/contracts.ts 且缺席 skip——该文件
    全仓已不存在，整门恒空转；ui2 真消费的 dashboard/employees/
    goals 六端点不在门内，顶层 gateway import 还让收集期依赖
    pycrdt。现 ui2 作者源必查 fail-closed（六端点真消费、
    workflows legacy-only 漂移提示），旧面 present-only（在位
    >=40 字段+嵌套照查、残缺照报、缺席不空转），gateway 惰性
    import，slow 只标 HTTP 用例。
    """
    import importlib.util

    import pytest

    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "test_contracts_drift_gate",
        root / "tests/test_contracts_drift_gate.py")
    assert spec is not None
    assert spec.loader is not None
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    check = gate._check_contracts_surface
    clean_ui2 = " ".join(gate.UI2_ENDPOINTS)

    def write(base: Path, rel: str, text: str) -> None:
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def legacy_contracts() -> str:
        fields = "; ".join(f"f{i}: number" for i in range(42))
        return (
            "export interface RosterPayload { totals: { employees: number };"
            " providers: { active: string } }\n"
            f"export interface Extra {{ {fields} }}\n")

    def build(base: Path, *, ui2: str | None,
              legacy: str | None) -> Path:
        base.mkdir(parents=True)
        if ui2 is not None:
            write(base, "ui2-clean/index.html", ui2)
        if legacy is not None:
            write(base, "console-src/src/lib/contracts.ts", legacy)
        return base

    # 步8 落定态：旧面缺席、ui2 齐全 -> 过（修前整门 skip 空转）。
    result = check(build(tmp_path / "a", ui2=clean_ui2, legacy=None))
    assert result == {"legacy_present": False, "declared_fields": 0}
    # ui2 缺席、旧面齐全 -> fail-closed，旧面不顶替。
    with pytest.raises(AssertionError, match="ui2 作者源缺失"):
        check(build(tmp_path / "b", ui2=None, legacy=legacy_contracts()))
    # ui2 掉一个端点 -> 照报。
    with pytest.raises(AssertionError, match="未真消费契约端点"):
        check(build(tmp_path / "c",
                    ui2=clean_ui2.replace("/v1/goals", ""), legacy=None))
    # ui2 新增消费 legacy-only 端点 -> 漂移照报。/v1/workflows 已于
    # ci-am 移入 UI2_ENDPOINTS 必查面、LEGACY_ONLY 现为空集，故合成
    # 探针端点验证门的判别力，不拿已合法消费的端点当漂移示例。
    gate.LEGACY_ONLY_ENDPOINTS = ("/v1/legacy-only-probe",)
    try:
        with pytest.raises(AssertionError, match="legacy-only"):
            check(build(tmp_path / "d",
                        ui2=clean_ui2 + " /v1/legacy-only-probe",
                        legacy=None))
    finally:
        gate.LEGACY_ONLY_ENDPOINTS = ()
    # 旧面在位残缺 -> 照报，不被 ui2 齐全掩盖。
    with pytest.raises(AssertionError, match="残缺照报"):
        check(build(tmp_path / "e", ui2=clean_ui2,
                    legacy="export interface X { a: number }\n"))
    # 双面齐全 -> 过且字段数如实。
    result = check(build(tmp_path / "f", ui2=clean_ui2,
                         legacy=legacy_contracts()))
    assert result["legacy_present"] is True
    assert result["declared_fields"] >= 40


def test_step4_ui2_present_must_be_signed_even_with_legacy() -> None:
    """第三十一批步4 真缺口：双面在位 + 只签 console 的旧签章
    此前放行未签章 ui2（默认入口）。现 ui2 在位即必签章；
    ui2-only 签章与双面双签照过，旧面单独签章（无 ui2）照过。"""
    from src.upgrade.console_contract import (
        FrontendContractError, build_stamp, verify_console_set,
    )
    import pytest as _pytest

    backend = 'API_CONTRACT_VERSION = "v-test"\n'
    console = {"console/index.html": b"<html>old</html>"}
    ui2 = {"ui2-workbench/index.html": b"<html>ui2</html>"}
    base = {"src/gateway/contract.py": backend.encode()}

    def pkg(stamp_files, **stamp_kw):
        stamp = build_stamp(
            stamp_kw.pop("console_files", {}),
            backend_contract="v-test", version="1", **stamp_kw)
        files = dict(base)
        files.update(stamp_files)
        files["frontend-contract.json"] = json.dumps(stamp).encode()
        return files

    # 双面在位、只签 console -> 拒绝（本批根修）。
    with _pytest.raises(FrontendContractError, match="ui2 产物未签章"):
        verify_console_set(pkg({**console, **ui2}, console_files=console))
    # 双面双签 -> 过。
    verify_console_set(pkg({**console, **ui2}, console_files=console,
                           ui2_files=ui2))
    # ui2-only 签章 -> 过；旧面单独签章（老包兼容）-> 过。
    verify_console_set(pkg(ui2, ui2_files=ui2))
    verify_console_set(pkg(console, console_files=console))


def test_step5_version_truth_and_selfupgrade_gate_frontend() -> None:
    """第三十一批步5：版本真相源与自升前端门已迁 frontend/，
    旧 console-src 不再是版本/构建门；selfmod 已改指 frontend
    （test_step5_selfmod_surface_repointed_to_frontend）。"""
    root = Path(__file__).resolve().parents[1]
    manifest = (root / "src/selfupgrade/manifest.py").read_text(encoding="utf-8")
    assert '"frontend" / "package.json"' in manifest
    assert '"console-src" / "package.json"' not in manifest
    gates = (root / "src/selfupgrade/gates.py").read_text(encoding="utf-8")
    assert 'frontend = repo / "frontend"' in gates
    assert '"build:islands"' in gates and '"typecheck"' in gates
    assert 'repo / "console-src"' not in gates
    pkg = json.loads((root / "frontend/package.json").read_text(encoding="utf-8"))
    assert pkg["scripts"]["typecheck"] and pkg["scripts"]["build:islands"]


def test_step6_legacy_module_reads_present_only() -> None:
    """第三十一批步6：w5/fullaccept 不再模块级读旧面（收集期
    FileNotFound），e18 旧面 present-only；ui2 等价钉在位。"""
    root = Path(__file__).resolve().parents[1]
    for rel in ("tests/test_w5_frontend_p2.py",
                "tests/test_fullaccept_frontend.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert "LEGACY_PRESENT" in text, rel
        assert "_legacy_only" in text, rel
        assert 'read_text(encoding="utf-8")\nAUTH' not in text, rel
    w5 = (root / "tests/test_w5_frontend_p2.py").read_text(encoding="utf-8")
    assert "test_ui2_local_session_channel_present" in w5
    full = (root / "tests/test_fullaccept_frontend.py").read_text(encoding="utf-8")
    assert "test_ui2_voice_status_uses_unified_request_channel" in full
    e18 = (root / "tests/w5_platform/test_e18_brand_tokens.py").read_text(
        encoding="utf-8")
    assert "present-only" in e18
