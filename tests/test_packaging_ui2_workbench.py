"""JARVIS 2.0 工作台随包分发回归（2026-12-17 打包盘点）。

缺陷：payload/升级包只带旧 console/，ui2-workbench/ 不入包，安装版
网关 /ui2 静默不挂载。本测试钉住全链：stage_payload 复制、Linux 探测树、
make_release 升级包、升级器 INSTALL_ROOTS、必备清单四处、构建脚本
LGPL/单文件/ISCC6/版本守卫。纯文本/AST 解析，不 import 业务模块。
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def _tuple_assign(rel: str, name: str) -> tuple:
    tree = ast.parse(_text(rel))
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        for target in targets:
            if isinstance(target, ast.Name) and target.id == name and node.value:
                return tuple(ast.literal_eval(node.value))
    raise AssertionError(f"{rel} 里找不到 {name}")


def test_stage_payload_copies_ui2_and_requires_it():
    text = _text("packaging/stage_payload.py")
    assert "def copy_ui2_workbench" in text
    assert "ui2_count = copy_ui2_workbench(app_dir)" in text
    required = _tuple_assign("packaging/stage_payload.py", "_INSTALL_REQUIRED_PATHS")
    assert "ui2-workbench/index.html" in required
    assert "ui2-workbench/adapter.js" not in required  # F-02 旧 fork 已删
    # 19 = 基础10 + 双引擎六项（sidecar 入口/go-engine/node.exe/
    # LICENSE/manifest/SBOM，第十九批 C）+ restic 三项（B09）
    # 22 + agent-desktop 三件（exe/LICENSE/manifest，AM 同步漏钉）
    # 25 已含 Activepieces 三件（piece-http 包/runner/manifest，B15）；
    # + 图标十件（jarvis.ico/PWA manifest+双图标/xiaotie+托盘五状态，
    # icon-check）= 35，逐项钉名不只数个数。
    assert len(required) == 35
    for rel in (
        "src/integrations/activepieces/runtime/node_modules/"
        "@activepieces/piece-http/package.json",
        "src/integrations/activepieces/runtime/runner.cjs",
        "packaging/activepieces-manifest.json",
        "assets/jarvis.ico", "ui2-workbench/manifest.webmanifest",
        "ui2-workbench/icons/icon-192.png",
        "ui2-workbench/icons/icon-512.png",
        "src/desktop/assets/xiaotie.ico",
        "src/desktop/assets/tray/idle.ico",
        "src/desktop/assets/tray/working.ico",
        "src/desktop/assets/tray/waiting.ico",
        "src/desktop/assets/tray/error.ico",
        "src/desktop/assets/tray/stopped.ico",
    ):
        assert rel in required, rel


def test_linux_probe_tree_and_upgrade_zip_carry_ui2():
    assert "copy_ui2_workbench(app_dir)" in _text("packaging/build_release.py")
    assert "ui2-workbench" in _tuple_assign("packaging/make_release.py", "APP_TREE_DIRS")
    required = _tuple_assign("packaging/make_release.py", "REQUIRED_RELEASE_FILES")
    assert "ui2-workbench/index.html" in required
    assert "ui2-workbench/adapter.js" not in required  # F-02 旧 fork 已删


def test_upgrade_manager_allows_ui2_root():
    assert "ui2-workbench" in _tuple_assign("src/upgrade/manager.py", "INSTALL_ROOTS")
    assert "ui2-workbench" in _tuple_assign(
        "src/upgrade/manager.py", "_STRICT_PRUNE_ROOTS"
    )


def test_required_list_four_places_include_ui2():
    assert "ui2-workbench/index.html" in _text("src/desktop/diagnostics.py")
    assert '"ui2-workbench/index.html"' in _text("Install-Jarvis.ps1")
    nsi = _text("installer/jarvis-setup.nsi")
    assert 'IfFileExists "$INSTDIR\\ui2-workbench\\index.html"' in nsi
    assert 'IfFileExists "$INSTDIR\\ui2-workbench\\adapter.js"' not in nsi


def test_windows_build_script_packaging_guards():
    ps1 = _text("packaging/build_windows_installer.ps1")
    # 工具链钉死 Inno Setup 6，不回退 5
    assert "Inno Setup 5" not in ps1
    assert "Inno Setup 6\\ISCC.exe" in ps1
    # -Version 不得与真源脱节
    assert "$Version -ne $sourceVersion" in ps1
    # LGPL 材料随交付归档 + 单文件工作台同源生成并登记校验和
    assert "release-gate\\lgpl-sources" in ps1
    assert "build-single-file.py" in ps1
    assert "JARVIS-2.0-workbench-single-file.html" in ps1
    assert "ui2-workbench\\index.html" in ps1
    # Living 素材缺失须显性拒包，不得装完才发现吉祥物/SW 缺失
    for rel in ("ui2-workbench\\sw.js", "ui2-workbench\\rig\\rig-engine.js",
                "ui2-workbench\\rig\\assets\\rig-00\\base.png",
                "ui2-workbench\\rig\\assets\\rig-14\\base.png"):
        assert rel in ps1
    stage = _text("packaging/stage_payload.py")
    assert '"rig/rig-engine.js"' in stage
    smoke = _text("packaging/smoke_payload.py")
    assert '"/ui2/rig/assets/rig-00/base.png"' in smoke
    assert "ui2_rig_asset" in smoke


def test_install_texts_are_zero_account():
    stage = _text("packaging/stage_payload.py")
    before = _text("installer/assets/BEFORE-INSTALL.txt")
    for text in (stage, before):
        assert "无账号、无注册、无登录墙" in text
        assert "管理员账号：填" not in text
        assert "在登录页用" not in text
    assert "CN=LIUHAO GLOBAL" in stage
    assert "CN=贾维斯" not in stage


def test_installer_entry_is_clean_baseline_verbatim():
    """2.0.2 起安装包工作台入口 = 清理版基线逐字副本，防双源漂移。

    ui2-clean/index.html 是唯一前端基线源；ui2-workbench/index.html
    是 payload/网关挂载位。两处字节不一致即构建入口已漂移，拒。
    rig/sw/manifest 仍随包（PWA 资产），adapter 内嵌于 index，清理版
    index 自包含、零外部 script，单文件构建注入 standalone 标记。
    """
    clean = (ROOT / "ui2-clean" / "index.html").read_bytes()
    entry = (ROOT / "ui2-workbench" / "index.html").read_bytes()
    assert entry == clean
    text = entry.decode("utf-8")
    assert "window.JarvisClean" in text
    assert '<script src="adapter.js"></script>' not in text
    assert "__JARVIS_STANDALONE__=true" not in text
    assert not (ROOT / "ui2-workbench/adapter.js").exists()
    for rel in ("ui2-workbench/sw.js",
                "ui2-workbench/manifest.webmanifest",
                "ui2-workbench/rig/rig-engine.js"):
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 0, rel
