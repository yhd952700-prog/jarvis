"""beauty6-b75: right-zone height collapse + position spacing.

Hughes screenshot defect: clicking 团队电脑 collapsed the right
zone (lower half white), middle composer jumped up, explanations
repeated. Root cause: #view-chat grid rows `auto 1fr` sized row 1
by the taller column, so shorter team content shrank the row.
Fix: single minmax(0,1fr) row, both columns full height, comp
scrolls internally; both scope tabs equal height, switching never
moves layout. Position spacing sitewide (Hughes nodded, entries
unchanged): one gap rhythm for chip rows / card grids / sections.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
COMP = ROOT / "frontend/src/workbench/computer-island.tsx"


def _b75():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b75" in host
    return host.split("beauty6-b75", 1)[1].split("</style>", 1)[0]


def test_chat_grid_single_row_no_collapse():
    css = _b75()
    assert "#view-chat.on{grid-template-rows:minmax(0,1fr);height:100%}" in css
    assert "#view-chat .chat,#view-chat .comp{min-height:0;height:100%}" in css
    assert ".comp{overflow-y:auto}" in css


def test_scope_tabs_equal_height_fill():
    css = _b75()
    assert ".comp-scope button{flex:1;min-height:var(--ctl)}" in css
    assert ".comp .screen{flex:1;min-height:0}" in css
    assert ".comp .team-row{flex:none}" in css


def test_position_spacing_one_rhythm():
    css = _b75()
    assert ".page .cards{gap:var(--sp-4)}" in css
    assert ".chip-row,.jc-skill-cats,.jc-apps-pills{gap:var(--sp-2)}" in css
    assert ".page section{margin-bottom:var(--sp-6)}" in css


def test_team_explanation_once():
    src = COMP.read_text(encoding="utf-8")
    assert "每位员工的电脑互相隔离，只能看自己的" not in src
    assert src.count("电脑未连接") <= 2
