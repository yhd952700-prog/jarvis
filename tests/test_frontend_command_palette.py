"""Command palette (fe-cmd): downshift useCombobox core replaces the
hand-rolled global-search dialog; host merges local employees/
settings/pages with backend bots/sessions/tasks through the single
adapter channel (globalSearch). One function, one implementation:
the old modal search dialog and the in-memory chat scan are deleted.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
AUTHOR = HTML.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
    HTML.split("/*__JARVIS_ISLANDS_END__*/")[-1]
PALETTE = (ROOT / "frontend/src/workbench/"
           "command-palette-island.tsx").read_text(encoding="utf-8")
MODAL = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
ENTRY = (ROOT / "frontend/src/workbench/entry.ts").read_text(
    encoding="utf-8")
MENUS = (ROOT / "frontend/src/workbench/menus-island.tsx").read_text(
    encoding="utf-8")
SECONDARY = (ROOT / "frontend/src/workbench/secondary-chunk.tsx"
             ).read_text(encoding="utf-8")


def test_downshift_core_is_the_palette_authority():
    pkg = json.loads((ROOT / "frontend/package.json").read_text(
        encoding="utf-8"))
    assert pkg["dependencies"]["downshift"] == "9.6.0"
    # cmdk belongs to form-island (form components), never the palette
    assert "cmdk" in pkg["dependencies"]
    assert 'from "cmdk"' not in PALETTE
    for term in ("useCombobox", "getInputProps", "getMenuProps",
                 "getItemProps", "highlightedIndex", "downshift",
                 "MIT", "mountGlobalSearch",
                 "isComposing", "jc-gs-item", "data-selected"):
        assert term in PALETTE, term
    for term in ("dangerouslySetInnerHTML", "<style", "data-act",
                 "fetch(", "new EventSource",
                 "ArrowDown\") {\n              e.preventDefault();\n"
                 "              setCur"):
        assert term not in PALETTE, term
    # ci18 perf: dialog (downshift) lazy-loads with the secondary
    # chunk; only the entry button stays first-screen (menus).
    assert 'from "./command-palette-island"' not in ENTRY
    assert 'export { mountGlobalSearch } from "./command-palette-island"' \
        in SECONDARY
    assert "mountGlobalSearchButton" in MENUS
    assert "mountGlobalSearchButton" not in PALETTE


def test_old_search_implementation_deleted():
    # Hand-rolled dialog gone from modal island.
    for term in ("mountGlobalSearch", "jcGsInput", "jc-gs-item",
                 "GlobalSearchItem"):
        assert term not in MODAL, term
    # Host: no in-memory chat scan, no index-based pick, no old
    # synchronous onQuery mapping.
    for term in ("Object.keys(chats)", "function pick(i)",
                 "return{g:it.g,t:it.t,s:it.s}",
                 "搜索 Bot、聊天、设置"):
        assert term not in AUTHOR, term
    # Selected style is the downshift highlighted state only.
    assert ".jc-gs-item.on{" not in AUTHOR
    assert '.jc-gs-item[data-selected="true"]{' in AUTHOR


def test_host_merges_backend_via_single_adapter_channel():
    # ci-i: palette host modularized to lazy global-search asset.
    host_all = AUTHOR + (ROOT / "ui2-clean/assets/global-search.js") \
        .read_text(encoding="utf-8")
    for term in ("JarvisAdapter.globalSearch(q,10,",
                 "curSpaceId()", "function globalSearch(query, limit, spaceId)",
                 'g:"员工"', 'g:"对话"', 'g:"任务"',
                 'g:"设置"', 'g:"页面"',
                 "workbench-", "goBot(botId)", 'goView("work")',
                 "部分后端搜索未返回", "后端搜索未连接",
                 "onQuery:collect", "onPick:pick"):
        assert term in host_all, term
    # Adapter globalSearch carries tasks from the real task ledger.
    for term in ('job("tasks", listTasks(undefined, spaceId)', "tasks: []",
                 "r.title || r.instruction || r.name"):
        assert term in host_all, term
    # Keyboard open stays the single host shortcut; menu morphology
    # (工作/组织架构/连接模型/设置, 用量 only inside settings) kept.
    assert 'String(ev.key).toLowerCase()==="k"' in host_all
    assert '["用量","usage","设置"]' in host_all


def test_counts_and_bundle_invariants():
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 7 !important exact-locked (ci-ddA beauty2 batch5 calendar +3),
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 7
    assert AUTHOR.count("data-act") == 0
    assert AUTHOR.count("!important") == 10
    assert AUTHOR.count("addEventListener") == 3  # DOMContentLoaded + JarvisClean.on dispatch + batchC adv fold toggle (2fb383c02), exact-locked
    # ci-cu exact lock 5: dnd-kit/focus-scope bundle mentions +
    # state-island pwaBanner class observer (beauty8 dual-banner
    # stacking, disconnects on cleanup); palette adds 0.
    assert HTML.count("MutationObserver") == 5
    # Dual entry byte-identical (sync-workbench.py contract).
    twin = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert twin == (ROOT / "ui2-clean/index.html").read_bytes()
