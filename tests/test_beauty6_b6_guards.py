"""Beauty round 6 batch 6 guards (all windows / all buttons,
horizontal comparison, shape unchanged) + Hughes 2026-12-26
16:54 screenshot defects (duplicate dead 3D entry, empty 3D
overview with no next step, office card Failed to fetch in the
single file) + 16:55 create-space window item-by-item audit.

Measured dual-end true-click audit + repro (desktop 1280x900,
mobile 390x844): chip font-weight splits 400/650 by context at
same h44/fs13/pad; sp-chip pad 8/12 vs chip 0/12; set-state-badge
pad 2/12 vs set-tag 0/12 at same h36/fs12; jc-sub-dot 9px vs
roster dot 10px; ph-head-key pad 8/12 vs chip 0/12.
Create-space modal measured 560x329 desktop: name input h44,
member chips h44 pad 8/12, foot keys h48; CEO listed as a
pickable member, no role/leader shown, confirm enabled with
empty name (error only after click), duplicate name only
reported after submit, empty error div always rendered.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
MODAL = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
CHUNK = (ROOT / "frontend/src/workbench/living3d-chunk.ts").read_text(
    encoding="utf-8")
BUILD = (ROOT / "ui2-clean/build-standalone.py").read_text(
    encoding="utf-8")


def test_b6_chip_one_weight_and_padding():
    assert ".chip{font-size:var(--fs-13);font-weight:var(--fw-med);" \
        "box-sizing:border-box}" in HOST
    assert ".sp-chip{display:inline-flex;align-items:center;" \
        "gap:var(--sp-2);padding:0 var(--sp-3)" in HOST
    assert ".ph-head-key{flex:none;padding:0 var(--sp-3)}" in HOST


def test_b6_badge_and_dot_one_shape():
    assert ".set-line .set-state-badge{display:inline-block;" \
        "font-size:var(--fs-12);font-weight:var(--fw-med);" \
        "color:var(--ink3);background:var(--surface-chip);" \
        "border-radius:var(--rd-pill);padding:0 var(--sp-3)" in HOST
    assert ".jc-sub-dot{width:10px;height:10px" in HOST


def test_b6_living3d_entry_singleton():
    # IIFE re-entry guard + per-tick dedupe/rebind: a cloned or
    # second-rendered entry can never sit beside the real one
    # as a dead duplicate (Hughes screenshot, two identical
    # brown buttons, click did nothing).
    assert "if(window.__jcLiving3DEntry)return;" \
        "window.__jcLiving3DEntry=true;" in HOST
    assert 'document.querySelectorAll("#jcLiving3DBtn")' in HOST
    assert "if(x!==btn)x.remove()" in HOST
    assert "btn.onclick=showOverview" in HOST


def test_b6_living3d_empty_overview_next_step():
    assert 'id="jcL3CreateSpace"' in HOST
    assert "openCreateCompany" in HOST
    assert "还没有空间" in HOST


def test_b6_living3d_single_file_assets_and_honest_fallback():
    # Standalone embeds the living3d assets; chunk resolves the
    # registry first, assetBase second (served form unchanged).
    assert "__JARVIS_LIVING3D_ASSETS__" in BUILD
    assert "__JARVIS_LIVING3D_ASSETS__" in CHUNK
    assert "素材加载失败" in HOST
    assert 'id="jcL3FbBack"' in HOST


def test_b6_space_create_window():
    # CEO manages all spaces: not a pickable member; role shown
    # on chips so the leader is visible; duplicate name caught
    # before submit; confirm disabled until named (create-Bot
    # alignment); error line only when there is an error.
    assert "existingNames" in MODAL
    assert "already" in MODAL or "已经有这个空间" in MODAL
    assert "maxLength={32}" in MODAL
    assert "disabled={busy || !name.trim() || dup}" in MODAL
    assert 'id="coErr"' not in MODAL
    assert "identity" in MODAL.split("SpaceCreateModal")[1] \
        .split("DraftCreateModal")[0]


def test_b6_chat_header_three_keys():
    # Hughes 2026-12-26 17:06: profile / split / right-zone
    # collapse icon key must say what it does and show state.
    assert "收起右区" in HOST and "展开右区" in HOST
    assert "aria-expanded" in HOST


def test_b6_header_print_never_covered():
    # Toggle lives in the header flow (not fixed overlay), chips
    # never wrap per-character, state persists.
    assert "position:fixed;right:var(--sp-4);top:var(--sp-4)" not in HOST
    assert "comp-toggle-lb" in HOST
    assert "jc-comp-off" in HOST
    assert "white-space:nowrap;flex:none" in HOST


def test_b6_right_zone_residuals():
    # No conclusion-evidence card in right zone; CEO counts say
    # unassigned; one unconnected placeholder; six keys explained.
    assert "mountFiles(c);\n mountEvidence" not in HOST
    assert "unassignedLeads" in HOST
    assert "停止、接管要连接后端后才能用" in HOST
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text()
    assert "未归属" in comp
    files = (ROOT / "frontend/src/workbench/files-island.tsx").read_text()
    assert "if (!snap.live) return null" in files


def test_b6_apps_skills_tools_separate_pages():
    # Hughes 17:31: separate pages, no duplicate top tabs; MCP
    # merged into chat-tools page; titles match menu entries.
    apps = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text()
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text()
    assert 'aria-label="能力中心"' not in apps
    assert 'aria-label="能力中心"' not in skills
    assert "外部工具接口" in skills
    # beauty6 b10 renamed chat-tools page to 工具
    assert 'id="view-tools" tabindex="-1" aria-label="工具"' in HOST  # ci22 page title via crumb/aria
    assert 'aria-label="聊天工具"' not in HOST
    assert "flex-wrap:wrap;overflow:visible" in HOST
