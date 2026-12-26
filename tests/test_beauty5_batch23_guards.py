"""第五轮美化批23守卫：底栏三弹窗统一 + 全按键怪清单登记。

Hughes 截图指菜单/通知/应用三弹窗怪。实测（1440x900，批22
固定名 efcb0214）：菜单 x10 w224 bottom836 白 rad16 pad8 项44；
通知 x14 w360 bottom828 米白 rad12 shadow-pop pad12 关闭32；
应用 x79 w208 right287（溢出左栏 271、应用键右缘 255）米色
rad16 项48。定位 JS 按 176 宽算、实际 208，右缘对不齐。
本批统一：宽 224（手机 320）、bg raised、border line、rad16、
shadow-float、pad8、项高 44、bottom 80（底栏顶上 8）、菜单/
通知 left16、应用右缘对齐应用键。形状不动（入口/底栏不变）。
全按键怪清单见 docs/visual-baseline-beauty5-batch23-20261226.md。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def _rule(css, sel):
    return re.findall(re.escape(sel) + r"\{([^}]*)\}", css)


def test_three_pops_unified_shell():
    menu = [r for r in _rule(IDX, "#menuPop") if "bottom:" in r]
    assert menu and "bottom:80px" in menu[0]
    assert "left:16px" in menu[0] and "width:224px" in menu[0]
    base = [r for r in _rule(IDX, ".menu-pop") if "position:fixed" in r]
    assert base and "background:var(--raised)" in base[0]
    assert "border:1px solid var(--line)" in base[0]
    assert "border-radius:var(--rd-16)" in base[0]
    assert "box-shadow:var(--shadow-float)" in base[0]
    assert "padding:var(--sp-2)" in base[0]

    notify = [r for r in _rule(IDX, ".jc-npanel")
              if "position:fixed" in r]
    assert notify and "left:16px" in notify[0]
    assert "bottom:80px" in notify[0]
    assert "width:min(224px,calc(100vw - 28px))" in notify[0]
    assert "background:var(--raised)" in notify[0]
    assert "border-radius:var(--rd-16)" in notify[0]
    assert "box-shadow:var(--shadow-float)" in notify[0]
    assert "padding:var(--sp-2)" in notify[0]

    apps = [r for r in _rule(IDX, ".apps-pop")
            if "position:fixed" in r]
    assert apps and "background:var(--raised)" in apps[0]
    assert "width:min(224px,calc(100vw - 28px))" in apps[0]
    assert "border-radius:var(--rd-16)" in apps[0]
    assert "box-shadow:var(--shadow-float)" in apps[0]
    assert "padding:var(--sp-2)" in apps[0]
    assert "background:var(--paper)" not in apps[0]


def test_three_pops_item_height_and_mobile_width():
    apps_btn = _rule(IDX, ".apps-pop button")
    assert apps_btn and "height:44px" in apps_btn[0]
    assert "height:48px" not in apps_btn[0]
    # mobile: all three same wider shell
    assert "body.mobile #menuPop{width:min(320px,calc(100vw - 28px))}" \
        in IDX
    assert "body.mobile .jc-npanel{width:min(320px,calc(100vw - 28px))}" \
        in IDX
    assert "body.mobile .apps-pop{width:min(320px,calc(100vw - 28px))}" \
        in IDX
    # empty notify shrinks
    empty = _rule(IDX, ".jc-nempty")
    assert empty and "min-height:56px" in empty[0]


def test_apps_pop_placement_aligns_anchor():
    # placement uses real width, right edge = anchor right edge,
    # bottom = foot top + 8, not the old 176px assumption
    assert "r.right-176" not in IDX
    assert "appsPop.offsetWidth" in IDX
    assert "closest(\".side-foot,.ph-foot\")" in IDX


def test_dual_entry_in_sync():
    for marker in ("bottom:80px;left:16px;width:224px",
                   "width:min(224px,calc(100vw - 28px))",
                   "appsPop.offsetWidth"):
        assert marker in IDX and marker in WB
