"""剩余5窗 live 终拍守卫（73/77/92/113/117，2026-12-24）。

73 C档待启用工具点启用真弹确认壳（危险色/等宽脚键，只拍取消）；
77 日历事件真在位、点事件出详情行、fc 行/日头44、新建日程行
文字不挤竖排；92 3D 入口键在组织架构页可达（space 视图无入口
曾致全屏层永远开不了）、键44；113 证据摘录展开/收起键44；
117 知识卡看分块详情真打开。命名统一例行（工具描述无例程）；
电脑控制/依据计数 summary44。不改定版三区/四入口/右区六键。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
CAL = (WB / "calendar-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
EVIDENCE = (WB / "evidence-island.tsx").read_text(encoding="utf-8")
KERNEL = (ROOT / "src/ai/tools/kernel_tools.py").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_w73_tool_enable_confirm_danger():
    assert 'kind: "tool-enable-confirm"' in SKILLS
    assert "确认启用 C 档工具" in SKILLS
    assert 'className="btn-p ic-danger"' in SKILLS
    assert "我确认，启用" in SKILLS


def test_w77_calendar_event_detail_and_rows44():
    assert "eventClick" in CAL
    assert ">收起</button>" in CAL  # ci22 short label, setSel(null)
    assert ".jc-cal .fc-list-event td{padding-top:var(--sp-3)" in CSS
    assert ".jc-cal .fc-list-day-cushion{padding-top:var(--sp-3)" in CSS
    assert ".jc-cal .set-row .tx{flex:1 1 220px}" in CSS
    assert ".jc-cal .jc-inline-acts{flex:2 1 320px}" in CSS


def test_w92_3d_entry_reachable_from_org():
    # fix-e(17): entry attached inside org/space page, not floating
    assert '["view-org",".page"]' in INDEX
    assert "jcLiving3DBtn" in INDEX
    assert "min-height:44px" in INDEX
    assert "3D 办公室总览" in INDEX


def test_w113_excerpt_expand_44():
    assert "看原文里的话" in EVIDENCE  # ci55 current label
    assert "收起原文" in EVIDENCE
    assert ".jc-ev-more{min-height:var(--ctl)" in CSS


def test_naming_and_summary44():
    assert "例程" not in KERNEL
    assert "例行模板库" in KERNEL
    assert "details.adv>summary{min-height:var(--ctl)" in CSS
