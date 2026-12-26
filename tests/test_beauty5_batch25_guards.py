"""第五轮美化批25守卫：全窗口全按键横向统一续。

Hughes: 美化要所有窗口、所有按键一起美化，点进去不怪。
批23怪清单第4/10/12类可量部分本批收敛（形状不动）：
- 禁用态透明度 .45 三处异档 -> 全局档 .55，光标统一 not-allowed。
- 焦点框异色 amber/ink3 三处 -> focus-ring 单源。
- 图标描边 msg-acts 1.8 -> 与菜单导航/svg 多数档 1.9。
- 死尺寸规则单源：msg-acts 28px/emoji-tabs 28,32px/
  mobile msg-acts ctl-sm 均被更高优先 ctl 规则覆盖，删除
  死规则，有效尺寸不变（ctl 44 双端）。
- p35-note 双壳冲突、jc-apps-row 双规则冲突合并单源，
  有效样式不变；apps-row 手机媒体规则移到基规则后生效。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def _rule(css, sel):
    return re.findall(re.escape(sel) + r"\{([^}]*)\}", css)


def test_disabled_one_opacity_tier():
    for sel in (".set-btn:disabled",
                ".jc-queue-acts button:disabled",
                ".jf-select-item[data-disabled]"):
        rules = [r for r in _rule(IDX, sel) if "cursor" in r]
        assert rules and "opacity:var(--op-disabled)" in rules[0], sel
        assert "cursor:not-allowed" in rules[0], sel
        assert "opacity:.45" not in rules[0], sel


def test_focus_ring_one_colour():
    for sel in (".ls-actor:focus-visible",
                ".jc-menu button:focus-visible",
                ".msg-acts button:focus-visible"):
        rules = _rule(IDX, sel)
        assert rules and "outline:2px solid var(--focus-ring)" in rules[0], sel


def test_icon_stroke_one_tier():
    rules = _rule(IDX, ".msg-acts button svg")
    assert rules and "stroke-width:1.9" in rules[0]
    assert "stroke-width:1.8" not in IDX


def test_dead_size_rules_single_source():
    acts = _rule(IDX, ".msg-acts button")
    assert acts and "28px" not in acts[0]
    assert ".msg-emoji-tabs button{min-width:28px}" not in IDX
    assert "body.mobile .msg-emoji-tabs button{min-width:32px}" not in IDX
    mobile = _rule(IDX, "body.mobile .msg-acts button")
    assert mobile and all("height:var(--ctl)" in r for r in mobile)
    # effective sizes unchanged: ctl rules still present
    assert ".msg .msg-acts button{min-width:var(--ctl);height:var(--ctl)" in IDX
    assert ".msg-emoji-panel .msg-emoji-tabs button{min-width:var(--ctl);height:var(--ctl)}" in IDX


def test_conflicting_shells_single_source():
    notes = _rule(IDX, ".set-wrap .p35-note")
    assert len(notes) == 1 and "background:var(--paper)" in notes[0]
    rows = _rule(IDX, ".jc-apps-row")
    shells = [r for r in rows if "background:var(--panel)" in r]
    assert len(shells) == 1 and "min-height:var(--ctl-lg)" in shells[0]
    # mobile media rule after base shell so it can take effect
    assert IDX.rindex("@media(max-width:760px){.jc-apps-grid") > \
        IDX.index(".jc-apps-row{display:flex")


def test_dual_entry_in_sync():
    for marker in (".set-btn:disabled{opacity:var(--op-disabled)",
                   ".msg-acts button svg{width:var(--sp-5);height:var(--sp-5);fill:none;stroke:currentColor;stroke-width:1.9"):
        assert marker in IDX and marker in WB
    assert IDX == WB
