"""创建 Bot 美化第一批守卫（beauty-audit P0 八处，2026-12-24）。

形态锁：第一位 CEO 一行浅色说明（无大棕条药丸）、第二次身份两张
小卡（选中描边加勾、CEO 已有注明，修复批A2第28项）、随机名字内嵌名字字段右端、
吉祥物名字 >10px 且选中单圈+浅底、取消/确认等高对称、未填确认
浅色禁用、滚动区与底栏分离、高级设置整行可点+右箭头。
既有逻辑不变：第一位预填贾维斯/管全部空间、部门仅成员。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSX = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_first_ceo_one_light_line_no_big_bar():
    assert "第一位是 CEO，管全部空间，向你汇报。" in TSX
    assert "jc-ceo-line" in TSX
    # 第一位不再渲染身份药丸段（seg 只在非 first 分支）
    assert 'first ? (\n    <p className="jc-ceo-line"' in TSX
    assert '"chief", "CEO"' not in TSX
    line = rule(".jc-ceo-line")
    assert "background" not in line  # 浅色说明，非棕条


def test_second_identity_two_small_cards():
    # 修复批A2第28项(Hughes截图):大胶囊改两张小卡,选中描边加勾
    assert "CEO 已有，选空间负责人或成员" in TSX
    cards = rule(".jc-identity-cards")
    assert "display:flex" in cards
    sel = rule(".jc-identity-card.sel")
    assert "border-color:var(--amber)" in sel
    assert "surface-selected" in sel
    assert "jc-identity-seg" not in TSX


def test_random_name_inside_name_field():
    assert "jc-name-wrap" in TSX and "jc-name-random" in TSX
    assert "chip-right" not in TSX  # 不再悬空右下
    wrap = TSX[TSX.find("jc-name-wrap"):TSX.find("/FormField")]
    assert 'id="fName"' in wrap and "换个名字" in wrap  # ci22 short label
    btn = rule(".jc-name-random")
    assert "position:absolute" in btn and "right:" in btn


def test_mascot_name_readable_single_ring_light_bg():
    span = rule(".avopt span")
    assert "var(--fs-11)" in span and "var(--fs-10)" not in span
    sel = rule(".avopt.sel")
    assert "border-color:var(--amber)" in sel
    assert "surface-selected" in sel
    assert ".avopt.sel{outline" not in CSS  # 去双圈
    assert "border:1.5px solid transparent" in rule(".avopt")


def test_cancel_confirm_symmetric():
    g = rule(".jc-create .modal-foot .btn-g")
    p = rule(".jc-create .modal-foot .btn-p")
    assert "flex:1 1 0" in g and "flex:1 1 0" in p
    assert "min-height:var(--ctl-modal)" in g and "min-height:var(--ctl-modal)" in p  # =48px
    assert "border:1px solid var(--border-strong)" in g  # 描边键


def test_unfilled_confirm_light_disabled():
    d = rule(".jc-create .modal-foot .btn-p:disabled")
    assert "surface-chip" in d and "var(--amber)" not in d
    assert "opacity:1" in d and "cursor:not-allowed" in d
    assert "disabled={!valid || busy}" in TSX


def test_scroll_area_separated_from_foot():
    assert "jc-create-scroll" in TSX
    scroll = rule(".jc-create-scroll")
    assert "overflow-y:auto" in scroll
    foot = rule(".jc-create .modal-foot")
    assert "position:static" in foot  # 底栏不覆盖滚动内容
    assert "overflow:hidden" in rule(".modal:has(>.jc-create)")


def test_advanced_full_row_with_chevron():
    s = rule(".jc-create details.adv>summary")
    assert "justify-content:space-between" in s
    assert "min-height:var(--ctl-modal)" in s  # =48px
    after = rule(".jc-create details.adv>summary::after")
    assert "›" in after


def test_existing_logic_kept():
    assert 'useState(first ? "贾维斯" : "")' in TSX
    assert 'bridge.initialDuty || (first ? "管全部空间，向你汇报" : "")' in TSX
    assert 'identity: first ? "chief" : "member"' in TSX
    assert 'adv.identity === "member" && (' in TSX  # 部门仅成员
    assert "归属空间：全部空间" in TSX
    en = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                    .read_text(encoding="utf-8"))
    assert "第一位是 CEO，管全部空间，向你汇报。" in en
    assert "第一位是 CEO，管全部空间，向你汇报。" in INDEX
