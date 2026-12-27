"""beauty6-b80 five-look continuation of b79 checker 16 defects:
breadcrumb logical parent (no fake history hierarchy) + stack dedupe,
mobile apps pills wrap compact (no long scroll/cut), cards no empty
tall (tools/channels/skills), section rows tight desktop+mobile,
apps/skills explanation dedup copy."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
H = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def _b80css():
    assert "beauty6-b80" in H
    seg = H.split("beauty6-b80", 1)[1].split("</style>", 1)[0]
    # cascade: b80 block must sit after b79 block in same style sheet
    assert H.index("beauty6-b79") < H.index("beauty6-b80")
    return seg

def test_crumb_logical_parent_not_history():
    seg = H.rsplit("beauty6-b40 owner-eye", 1)[1][:6000]
    assert 'PARENTS={calendar:"work-tasks"}' in seg
    assert "parent=PARENTS[cur]||null" in seg
    assert "parent=stack.length" not in seg

def test_nav_stack_dedupes_no_rewind():
    seg = H.rsplit("beauty6-b40 owner-eye", 1)[1][:6000]
    assert "stack.indexOf(target)" in seg
    assert "stack.slice(0,ix)" in seg

def test_mobile_pills_wrap_compact():
    c = _b80css()
    assert ".jc-apps-pills{flex-wrap:wrap;overflow:visible;mask-image:none" in c

def test_cards_no_empty_tall():
    c = _b80css()
    assert ".cards{align-items:start}" in c
    assert ".app-card{height:auto" in c
    assert ".jc-builtin-status{margin-top:0}" in c

def test_section_rows_tight_both():
    c = _b80css()
    assert ".jc-sec-row{margin:var(--sp-3) 0 var(--sp-2)}" in c
    assert "#phAppsWrap section" in c

def test_explanation_dedup_copy():
    # apps: duplicate count line gone; skills: third explanation gone
    apps = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text(encoding="utf-8")
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(encoding="utf-8")
    assert "先连推荐的几个" not in apps
    assert "按分类或搜索找技能" not in skills

def test_checker_fixes():
    seg = H.rsplit("beauty6-b40 owner-eye", 1)[1][:7000]
    assert '"work-tasks"' in seg  # back to work must not land chat
    c = _b80css()
    assert "#channelsWrap .app-card" in c and "height:auto" in c
    assert "#view-models .mh" in c
