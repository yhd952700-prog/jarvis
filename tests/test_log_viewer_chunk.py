"""日志查看器 chunk 契约（2026-12-19 前端新建议 B 片C）。

@tanstack/react-virtual + anser（MIT）为独立懒加载 ES chunk：
构建落 ui2-clean/assets/log-viewer.js，sync-workbench.py 同步
ui2-workbench/assets/，/ui2 同源 dynamic import，打开日志面
（设置>审计记录查看日志 / 任务执行日志弹窗）才加载，首屏
islands IIFE 零查看器本体。数据走 adapter 单通道 opsAudit
（limit=500，计数行与查看器共用同一份），行内只摊时间/动作
枚举/分类/详情项数，不摊 actor/target/details 原串；旧手写
steps 列表渲染已删，查看器为唯一日志行面（终端呈现归 xterm
chunk，不双做）。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHUNK_SRC = ROOT / "ui2-clean" / "assets" / "log-viewer.js"
CHUNK_DST = ROOT / "ui2-workbench" / "assets" / "log-viewer.js"
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
AUTHOR = re.sub(
    r"/\*__JARVIS_ISLANDS_START__\*/.*?/\*__JARVIS_ISLANDS_END__\*/",
    "/*ISLANDS*/", INDEX, flags=re.S)
LINES_TS = (ROOT / "frontend/src/workbench/log-lines.ts").read_text(
    encoding="utf-8")
CHUNK_TS = (ROOT / "frontend/src/workbench/log-viewer.tsx").read_text(
    encoding="utf-8")
MODAL_TS = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
SETTINGS_TS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
# ci-i 2026-12-21: settings host surface modularized to lazy asset
# (host-modular); audit-lines assembly lives there, adapter in host.
HOST_SETTINGS = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")


def test_log_viewer_dependency_declared_and_locked():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    assert pkg["dependencies"]["@tanstack/react-virtual"] == "^3.15.4"
    assert pkg["dependencies"]["anser"] == "^2.4.0"
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text())
    pkgs = lock["packages"]
    assert pkgs["node_modules/@tanstack/react-virtual"]["version"] == "3.15.4"
    assert pkgs["node_modules/@tanstack/react-virtual"]["license"] == "MIT"
    assert pkgs["node_modules/@tanstack/virtual-core"]["version"] == "3.22.2"
    assert pkgs["node_modules/@tanstack/virtual-core"]["license"] == "MIT"
    assert pkgs["node_modules/anser"]["version"] == "2.4.0"
    assert pkgs["node_modules/anser"]["license"] == "MIT"
    assert "build:logviewer" in pkg["scripts"]
    assert "vite.logviewer.config.ts" in pkg["scripts"]["build:islands"]


def test_chunk_built_synced_and_exports_mount():
    assert CHUNK_SRC.is_file() and CHUNK_DST.is_file()
    assert (hashlib.md5(CHUNK_SRC.read_bytes()).hexdigest()
            == hashlib.md5(CHUNK_DST.read_bytes()).hexdigest())
    chunk = CHUNK_SRC.read_text(encoding="utf-8")
    assert "as mount" in chunk  # mount(el, props, bridge) 导出
    assert "data-log-viewer" in chunk
    assert "搜索日志" in chunk and "跟随最新" in chunk  # ci22 label
    sync = (ROOT / "ui2-clean/sync-workbench.py").read_text(encoding="utf-8")
    assert "assets" in sync and "_sync_assets" in sync


def test_first_screen_zero_viewer_lazy_import_only():
    # 首屏只带 loader + 行组装，不带虚拟滚动/ANSI 本体
    assert '"log-viewer.js"' in INDEX  # lazy-chunk bare name (ci-i)
    assert "ansiToJson" not in INDEX
    assert "useVirtualizer" not in INDEX
    assert 'lazyImport<LogViewerModule>("log-viewer.js")' in LINES_TS
    assert 'from "./lazy-chunk"' in LINES_TS
    # 两个日志面共用同一查看器，加载失败诚实回落纯文本行
    assert "loadLogViewer" in MODAL_TS and "stepLogLines" in MODAL_TS
    assert "loadLogViewer" in SETTINGS_TS and "auditLogLines" in SETTINGS_TS
    assert '{auditLogOpen ? "收起审计日志" : "查看审计日志"}' in SETTINGS_TS
    assert "日志组件加载失败" in MODAL_TS
    assert "日志组件加载失败" in SETTINGS_TS
    # 旧手写 steps 列表渲染已删
    assert 'className="bc-item"' not in MODAL_TS


def test_single_channel_sanitized_lines_no_raw_strings():
    # adapter 单通道：同端点恰好一处调用，limit=500 计数/查看器共用
    assert HOST_SETTINGS.count("A.opsAudit()") == 1
    assert AUTHOR.count('request("/v1/owner/audit?limit=500")') == 1
    assert "auditLines:opsAuditLines()" in HOST_SETTINGS
    # 脱敏组装：只读 action/created_at/details 键数，不摊原串字段
    helper = HOST_SETTINGS[HOST_SETTINGS.index("function opsAuditLines()"):]
    helper = helper[:helper.index("function opsAuditRecordView()")]
    assert "Object.keys(x.details).length" in helper
    for leaked in ("x.actor", "x.target", "JSON.stringify"):
        assert leaked not in helper, leaked
    # chunk 纯呈现：不直连后端
    assert "/v1/" not in CHUNK_TS
    assert "fetch(" not in CHUNK_TS
    assert "innerHTML" not in CHUNK_TS
    assert "useVirtualizer" in CHUNK_TS and "ansiToJson" in CHUNK_TS


def test_author_counts_and_dual_entry():
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 7 !important exact-locked (ci-ddA beauty2 batch5 calendar +3),
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 7
    assert AUTHOR.count("data-act") == 0
    assert AUTHOR.count("addEventListener") == 3  # DOMContentLoaded + JarvisClean.on dispatch + batchC adv fold toggle (2fb383c02), exact-locked
    assert AUTHOR.count("!important") == 10
    clean = hashlib.md5(
        (ROOT / "ui2-clean/index.html").read_bytes()).hexdigest()
    bench = hashlib.md5(
        (ROOT / "ui2-workbench/index.html").read_bytes()).hexdigest()
    assert clean == bench


def test_oss_notice_sbom_registered():
    oss = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    assert '"@tanstack/react-virtual"' in oss and '"anser"' in oss
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "TanStack Virtual (MIT License" in notice
    assert "Anser (MIT License" in notice
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text())
    names = {c.get("name") for c in sbom["components"]}
    assert {"@tanstack/react-virtual", "@tanstack/virtual-core",
            "anser"} <= names
    tpn = (ROOT / "docs/compliance/THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8")
    assert "@tanstack/react-virtual | 3.15.4" in tpn
    assert "anser | 2.4.0" in tpn
    assert (ROOT / "docs/compliance/licenses/TanStackVirtual-MIT.txt").is_file()
    assert (ROOT / "docs/compliance/licenses/Anser-MIT.txt").is_file()
