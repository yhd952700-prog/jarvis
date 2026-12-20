"""xterm 终端呈现 chunk 契约（2026-12-19 触发候选装入片C）。

@xterm/xterm + @xterm/addon-fit（MIT）为独立懒加载 ES chunk：
构建落 ui2-clean/assets/，sync-workbench.py 同步 ui2-workbench/assets/，
/ui2 同源 dynamic import，打开右区终端才加载，首屏 islands IIFE
零 xterm。后端契约不变：argv 请求/响应 + 逐条 approval_id，非 pty；
xterm 只呈现真实历史/输出，输入走既有 onSubmit/onExecute 审批门
（adapter 单通道，chunk 内无 /v1/ 直连），诚实标注非实时 pty。
"""
from __future__ import annotations

import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHUNK_SRC = ROOT / "ui2-clean" / "assets" / "xterm-terminal.js"
CHUNK_DST = ROOT / "ui2-workbench" / "assets" / "xterm-terminal.js"
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
HOST = (ROOT / "frontend/src/workbench/terminal-island.tsx").read_text(
    encoding="utf-8")
CHUNK_TS = (ROOT / "frontend/src/workbench/xterm-terminal.tsx").read_text(
    encoding="utf-8")


def test_xterm_dependency_declared_and_locked():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert pkg["dependencies"]["@xterm/xterm"] == "^6.0.0"
    assert pkg["dependencies"]["@xterm/addon-fit"] == "^0.11.0"
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    pkgs = lock["packages"]
    assert pkgs["node_modules/@xterm/xterm"]["version"] == "6.0.0"
    assert pkgs["node_modules/@xterm/xterm"]["license"] == "MIT"
    assert pkgs["node_modules/@xterm/addon-fit"]["version"] == "0.11.0"
    assert pkgs["node_modules/@xterm/addon-fit"]["license"] == "MIT"
    assert "build:xterm" in pkg["scripts"]


def test_chunk_built_synced_and_exports_mount():
    assert CHUNK_SRC.is_file() and CHUNK_DST.is_file()
    assert (hashlib.md5(CHUNK_SRC.read_bytes()).hexdigest()
            == hashlib.md5(CHUNK_DST.read_bytes()).hexdigest())
    chunk = CHUNK_SRC.read_text(encoding="utf-8")
    assert "as mount" in chunk  # mount(el, props, bridge) 导出
    assert "非实时 pty" in chunk  # 诚实标注，不造假 pty
    sync = (ROOT / "ui2-clean/sync-workbench.py").read_text(encoding="utf-8")
    assert "assets" in sync and "_sync_assets" in sync


def test_first_screen_zero_xterm_lazy_import_only():
    # 首屏只带 loader，不带 xterm 本体
    assert "assets/xterm-terminal.js" in INDEX
    assert "xterm-viewport" not in INDEX
    assert "FitAddon" not in INDEX
    # 宿主 dynamic import 同源 chunk，失败回落结构化历史
    assert 'new URL("assets/xterm-terminal.js", document.baseURI)' in HOST
    assert "import(/* @vite-ignore */ url)" in HOST
    assert "xterm 组件加载失败，已回落结构化历史" in HOST
    # 审批门文案与既有控件不变
    assert "每命令须逐条审批" in HOST


def test_chunk_presentation_only_approval_gate_single_channel():
    # 输入只走既有 bridge 审批门，不直连后端、不造假实时流
    assert "bridgeRef.current.onSubmit(cmd)" in CHUNK_TS
    assert "bridgeRef.current.onExecute(cmd, s.pendingApproval)" in CHUNK_TS
    assert "/v1/" not in CHUNK_TS
    assert "fetch(" not in CHUNK_TS
    assert "WebSocket" not in CHUNK_TS
    # 历史消毒（后端已消毒，前端纵深防御）+ 真实字段呈现
    assert "clean(" in CHUNK_TS
    for field in ("exit_code", "approval_id", "stdout", "stderr", "truncated"):
        assert field in CHUNK_TS, field


def test_oss_notice_sbom_registered():
    oss = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert '"@xterm/xterm"' in oss and '"@xterm/addon-fit"' in oss
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "xterm.js (MIT License" in notice
    assert "xterm is not included" not in notice
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text())
    names = {c.get("name") for c in sbom["components"]}
    assert {"@xterm/xterm", "@xterm/addon-fit"} <= names
    tpn = (ROOT / "docs/compliance/THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8")
    assert "@xterm/xterm | 6.0.0" in tpn
    assert (ROOT / "docs/compliance/licenses/Xterm-MIT.txt").is_file()
