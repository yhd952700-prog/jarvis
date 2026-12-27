"""第五轮美化批24守卫：全窗口全按键横向统一。

Hughes: 美化要所有窗口、所有按键一起美化，点进去不怪。
批23怪清单第1-3/5/6类本批收敛（形状不动，入口/位置不变）：
- 图标键异常档 38px（.iconbtn/.comp-toggle）-> 顶栏档 40px，
  与 create-plus/space-sel/search 同档。
- 连接本机后端 min-height 32px（全页最小键）-> ctl-sm 36px。
- 通知头键（关闭/全部已读）32px -> 桌面 40px、手机 44px，
  与 modal-close 44 同族。
- 字面 36px 控件高（set-sel/set-in/emoji/msg-acts）-> ctl-sm
  token 单源，数值不变防漂移。
- 浮层阴影 pop/float 两档混用 -> 全浮层 shadow-float；
  圆角分档保留：小浮层 rd-12 / 大弹窗 rd-16 / 模态 rd-24。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")


def _rule(css, sel):
    return re.findall(re.escape(sel) + r"\{([^}]*)\}", css)


def test_icon_keys_align_top_tier_40():
    icon = _rule(IDX, ".iconbtn")
    assert icon and "width:40px;height:40px" in icon[0]
    assert "38px" not in icon[0]
    # beauty6批6: toggle 入 header 流 static pill, 高 ctl44 非40图标档
    toggle = [r for r in _rule(IDX, ".comp-toggle")
              if "position:static" in r]
    assert toggle and "height:var(--ctl)" in toggle[0]
    assert "width:auto" in toggle[0]
    # top tier peers unchanged (shape)
    plus = _rule(IDX, ".create-plus")
    assert any("width:40px;height:40px" in r for r in plus)


def test_connect_and_notify_head_keys_not_smallest():
    conn = _rule(IDX, ".jc-connect-local")
    assert conn and "min-height:var(--ctl-sm)" in conn[0]
    assert "border-radius:var(--rd-12)" in conn[0]
    assert "min-height:var(--sp-8)" not in conn[0]
    head = _rule(IDX, "body .jc-npanel .hd button")
    # beauty6批3: 通知头键 40(sp-10)->ctl44, 与 modal-close 同族
    assert head and "height:var(--ctl)" in head[0]
    assert "min-height:var(--ctl)" in head[0]
    assert "var(--sp-8)" not in head[0]
    assert "var(--sp-10)" not in head[0]
    assert "body.mobile .jc-npanel .hd button" in IDX
    mobile = _rule(IDX, "body.mobile .jc-npanel .hd button")
    assert mobile and "height:var(--ctl)" in mobile[0]


def test_literal_36_control_heights_use_ctl_sm_token():
    for sel in (".set-sel", ".set-in"):
        rules = _rule(IDX, sel)
        assert rules and "height:var(--ctl-sm)" in rules[0], sel
        assert "height:36px" not in rules[0], sel
    emoji = _rule(IDX, ".msg-emoji-grid button")
    assert emoji and "height:var(--ctl-sm)" in emoji[0]
    # batch25: dead ctl-sm rule removed; effective mobile size
    # was always ctl (higher/later rules), now single source.
    acts = _rule(IDX, "body.mobile .msg-acts button")
    assert acts and all("height:var(--ctl)" in r for r in acts)
    assert all("min-width:var(--ctl)" in r for r in acts)


def test_floating_surfaces_one_shadow_tier():
    # no floating surface uses shadow-pop any more; token def may stay
    uses = re.findall(r"box-shadow:var\(--shadow-pop\)", IDX)
    assert uses == []
    for sel in (".msg-emoji-panel", ".notify-card", ".toast",
                ".jf-select-content", ".jc-mention"):
        rules = [r for r in _rule(IDX, sel) if "box-shadow" in r]
        assert rules and "box-shadow:var(--shadow-float)" in rules[0], sel
    # radius tiers documented by shell rules: modal 24 / pops 16
    modal = [r for r in _rule(IDX, ".modal")
             if "box-shadow" in r]
    assert modal and "border-radius:var(--rd-24)" in modal[0]
    assert "box-shadow:var(--shadow-float)" in modal[0]


def test_dual_entry_in_sync():
    for marker in (".iconbtn{width:40px;height:40px",
                   "min-height:var(--ctl-sm);line-height:var(--lh-snug)",
                   "body .jc-npanel .hd button{min-width:var(--ctl);height:var(--ctl)"):
        assert marker in IDX and marker in WB
    assert IDX == WB
