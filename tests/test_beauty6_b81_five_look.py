"""beauty6-b81: b80 checker residual 11 defects.
Two filter sets hierarchy, skills/tools copy dedup, card bottoms
aligned (stretch + foot pinned, no ragged bottoms), detail crumb,
org create-employee dedup in empty state, settings pill right side,
vault controls two rows, calendar duplicate title, left rail empty
fill, tool Chinese names, orphan card spans row.
Specificity: b81 block after b80; ID-level rules where ID rules exist.
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
H = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
W = ROOT / "frontend/src/workbench"

def _b81css():
    assert "beauty6-b81" in H
    assert H.index("beauty6-b80") < H.index("beauty6-b81")
    return H.split("beauty6-b81", 1)[1].split("</style>", 1)[0]

def test_apps_one_filter_hierarchy():
    apps = (W / "apps-island.tsx").read_text(encoding="utf-8")
    assert "已连接 {snap.connectedCount} 个" not in apps  # dup of chip
    assert "jc-filter-lab" in apps  # category row labelled secondary
    c = _b81css()
    assert ".jc-apps-pills .chip" in c  # pills smaller than status chips

def test_skills_tools_copy_dedup():
    s = (W / "skills-island.tsx").read_text(encoding="utf-8")
    assert "默认开启（绿色），点开关可关" not in s
    assert "全部工具目录，连接后可开关" not in s

def test_card_bottoms_aligned():
    c = _b81css()
    assert ".cards{align-items:stretch}" in c
    assert "margin-top:auto" in c  # foot pinned, bottoms one line

def test_detail_crumb_not_chat():
    # ci55: b40 segment window outgrown; pin whole-host equivalents
    assert 'id==="detail"?"chat"' not in H
    assert "#ph-detail .jc-crumb{display:flex!important}" in H
    assert "org-empty-guide" in H  # header create hidden when guide

def test_settings_pill_right():
    cards = (W / "cards-island.tsx").read_text(encoding="utf-8")
    seg = cards.split("function PushRow", 1)[1][:1600]
    assert seg.index("set-ctl") < seg.index("set-state-badge")

def test_vault_two_rows():
    org = (W / "org-stage-island.tsx").read_text(encoding="utf-8")
    seg = org.split("export function VaultView", 1)[1].split("{snap.err", 1)[0]
    assert seg.count("style={rowFlex}") <= 2
    assert "jc-vault-row" in org

def test_calendar_no_dup_title():
    cal = (W / "calendar-island.tsx").read_text(encoding="utf-8")
    assert '<div className="k">日历</div>' not in cal

def test_left_rail_empty_fill_and_orphan():
    c = _b81css()
    assert ".roster-empty-note{" in c and "justify-content:center" in c
    assert "nth-child(odd):last-child" in c

def test_tool_chinese_names():
    s = (W / "skills-island.tsx").read_text(encoding="utf-8")
    assert "TOOL_ZH" in s and "计算器" in s and "二维码" in s
    assert "<b>{c[0]}</b>" not in s
