"""Trigger-frontend slice A: React Flow lazy chunk contract.

React Flow (@xyflow/react, MIT) is a standalone lazy ES chunk
(ui2-clean/assets/org-flow.js -> ui2-workbench/assets/org-flow.js),
dynamic-imported only when the org surface opens. Hierarchy/layout
authority stays in org-layout.ts; data comes from the existing org
snapshot single channel; the static chart is the loading/offline
fallback. First-screen islands carry only the loader shell.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_xyflow_dependency_registered():
    pkg = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    assert pkg["dependencies"]["@xyflow/react"].startswith("^12")
    assert pkg["scripts"]["build:org-flow"].endswith("vite.org-flow.config.ts")
    lock = (ROOT / "frontend/package-lock.json").read_text(encoding="utf-8")
    assert '"node_modules/@xyflow/react"' in lock
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    for name in ('"@xyflow/react"', '"@xyflow/system"', "zustand", "classcat"):
        assert name in registry, name
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "React Flow (MIT)" in notice and "webkid" in notice


def test_chunk_source_contract():
    src = (ROOT / "frontend/src/workbench/org-flow-chunk.tsx").read_text(encoding="utf-8")
    assert 'from "@xyflow/react"' in src and "MIT" in src
    # mount(el, props, bridge) lazy-chunk contract; the unused
    # generic graph placeholder was replaced by the real workflow
    # graph editor (global29-C, same lazy chunk).
    assert "export function mount(" in src
    assert "export function mountWorkflow(" in src
    assert "OrgFlowProps" in src and "GraphFlowProps" not in src
    # org-layout remains the hierarchy/layout authority.
    assert 'from "./org-layout"' in src
    assert "buildOrgTree" in src and "layoutOrganization" in src
    # Rendering layer only: no fetch, no second data channel.
    assert "fetch(" not in src and "EventSource" not in src
    # Morphology: existing node card classes + design tokens.
    assert 'className="node"' in src and "var(--border-strong)" in src
    cfg = (ROOT / "frontend/vite.org-flow.config.ts").read_text(encoding="utf-8")
    assert "ui2-clean/assets" in cfg and "emptyOutDir: false" in cfg
    assert 'formats: ["es"]' in cfg


def test_islands_shell_lazy_and_fallback():
    src = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(encoding="utf-8")
    # 懒加载单入口 lazy-chunk：loader 只报 chunk 名，assets/ 路径与
    # @vite-ignore 在 lazyImport 唯一权威（standalone blob 同口径）。
    assert 'lazyImport<OrgFlowModule>("org-flow.js")' in src
    lazy = (ROOT / "frontend/src/workbench/lazy-chunk.ts").read_text(encoding="utf-8")
    assert "@vite-ignore" in lazy and '"assets/" + name' in lazy
    assert "OrgStaticView" in src  # loading/offline fallback retained
    assert "组织图交互层未加载" in src  # failure labelled, not hidden
    # The islands entry never statically imports the chunk/React Flow.
    entry = (ROOT / "frontend/src/workbench/entry.ts").read_text(encoding="utf-8")
    assert "xyflow" not in entry and "org-flow" not in entry
    html = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
    # loader shell 在 secondary-islands chunk（org-stage 所在），
    # 首屏 index 不带 React Flow 本体。
    secondary = (ROOT / "ui2-clean/assets/secondary-islands.js").read_text(
        encoding="utf-8", errors="ignore")
    assert "org-flow.js" in secondary
    assert "react-flow__" not in html  # React Flow itself is not


def test_chunk_built_and_synced():
    src = ROOT / "ui2-clean/assets/org-flow.js"
    dst = ROOT / "ui2-workbench/assets/org-flow.js"
    assert src.is_file() and dst.is_file()
    assert hashlib.md5(src.read_bytes()).hexdigest() == \
        hashlib.md5(dst.read_bytes()).hexdigest()
    body = src.read_text(encoding="utf-8", errors="ignore")
    assert "react-flow" in body
    sync = (ROOT / "ui2-clean/sync-workbench.py").read_text(encoding="utf-8")
    assert "DEFAULT_ASSETS_SRC" in sync and "DEFAULT_ASSETS_DST" in sync
