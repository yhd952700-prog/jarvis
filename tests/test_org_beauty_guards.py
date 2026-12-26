"""组织架构美化守卫（beauty-audit P0 组织架构，2026-12-24）。

形态锁：Hughes 顶层卡片居中（非一行字）、汇报链小字只留一处、
画布高度按内容收拢、CEO 居中（fitView + 预告卡尺寸）、
React Flow attribution 按 MIT/免费版署名要求保留可见只弱化、
缩放键暖色圆角、组织管理表单控件等宽对齐（下拉触发器不吃
执行键偏移）、空态 guide 链条四段+创建键。
真实能力不变：真实数据/创建/编辑/空间选择/拖拽改归属/组织
管理动作桥接不动，布局唯一权威 org-layout 不动。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSX = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text(
    encoding="utf-8")
FLOW = (ROOT / "frontend/src/workbench/org-flow-chunk.tsx").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_hughes_owner_card_centered_not_one_line():
    # Hughes 是卡片组件，静态与 Flow 两路共用，不再一行字 root
    assert "function HughesCard" in TSX
    assert TSX.count("<HughesCard") == 2
    assert 'className="org-root"' not in TSX
    card = TSX[TSX.find("function HughesCard"):TSX.find("function OrgStaticView")]
    assert "<b>Hughes</b>" in card
    assert "所有者 · 最终决定" in card
    # 与员工卡同宽同圆角同阴影，居中，暖色描边区分顶层
    owner = rule(".org-owner")
    assert "width:250px" in owner and "border-radius:var(--rd-16)" in owner
    assert "box-shadow:var(--shadow-card)" in owner
    assert "var(--amber)" in owner
    wrap = rule(".org-owner-wrap")
    assert "align-items:center" in wrap


def test_reporting_chain_text_only_once():
    # 汇报链小字只在 Hughes 卡下出现一处（源码一处定义）
    # 批E(16): 汇报链文字行已删（组织图本身即链），只剩一处视觉连接线
    # + 空态 guide 链条段；旧文字不得回潮重复。
    assert "汇报链：成员 → 空间负责人 → CEO → Hughes" not in TSX
    assert TSX.count('className="org-owner-link"') == 1
    assert TSX.count('className="org-empty-chain"') == 1
    # 空态卡不带 chain（guide 链条段说明，不重复说同一件事）
    assert "<HughesCard chain={snap.employees.length > 0} />" in TSX
    assert "<HughesCard chain />" in TSX


def test_canvas_height_by_content_and_ceo_centered():
    # 去掉 300px 下限撑空白，高度按布局内容收拢
    assert "Math.max(300" not in FLOW
    assert "layout.height * scale + 16" in FLOW
    # fitView 居中 + 预告卡尺寸，首帧按真边界居中
    assert "fitView" in FLOW and "initialWidth: 250" in FLOW
    assert "initialHeight: 88" in FLOW
    # 静态画布 sizer 居中保留
    assert "margin:0 auto" in rule(".org-sizer")


def test_attribution_kept_visible_only_weakened():
    # MIT/免费版署名保留：两处 hideAttribution:false，绝不隐藏
    assert FLOW.count("hideAttribution: false") == 2
    assert "hideAttribution: true" not in FLOW
    assert "attribution" in FLOW and "MIT" in FLOW
    m = re.search(r"\.react-flow__attribution\{([^}]*)\}", FLOW)
    assert m
    body = m.group(1)
    assert "display:none" not in body and "visibility:hidden" not in body
    assert "background:transparent" in body
    assert "color:var(--ink3)" in body and "font-size:10px" in body
    assert "border:none" in body


def test_controls_warm_rounded():
    m = re.search(r"\.react-flow__controls\{([^}]*)\}", FLOW)
    assert m
    body = m.group(1)
    assert "border-radius:var(--rd-12)" in body
    assert "box-shadow:var(--shadow-card)" in body
    assert "var(--panel)" in body
    m2 = re.search(r"\.react-flow__controls-button\{([^}]*)\}", FLOW)
    assert m2 and "var(--panel)" in m2.group(1)
    assert "background:#fff" not in FLOW and "background:white" not in FLOW


def test_org_form_controls_equal_width_aligned():
    # 下拉触发器与输入框/文本域同宽同封顶同底色，margin 归零
    assert "details.jc-adv label .jf-select" in CSS
    m = re.search(
        r"details\.jc-adv label select[^{]*\{([^}]*)\}", CSS)
    assert m
    body = m.group(1)
    assert "width:100%" in body and "max-width:440px" in body
    assert "margin-left:0" in body
    # 执行键偏移只给 jc-adv-run，不再误伤所有 button（含下拉触发器）
    assert "details.jc-adv button{min-height:var(--ctl);border-radius:var(--rd-12)}" \
        in CSS
    assert "details.jc-adv .jc-adv-run{margin-left:var(--layout-roster-inset)}" in CSS
    assert 'className="btn-p jc-adv-run"' in TSX
    # 组织页专属收窄，左标签定宽行式保留，手机上下排保留
    assert "details.jc-adv-org{max-width:var(--win-lg)}" in CSS
    assert TSX.count('className="jc-adv-org"') == 2
    assert "grid-template-columns:168px minmax(0,1fr)" in CSS
    assert "details.jc-adv .jc-adv-run{margin-left:0;width:100%}" in CSS


def test_empty_guide_chain_and_create():
    guide = TSX[TSX.find("org-empty-guide"):]
    guide = guide[:guide.find("</div>")]
    for seg in ("Hughes", "CEO", "空间负责人", "成员"):
        assert seg in guide, seg
    assert "创建第一位员工（CEO）后，组织图按汇报链自动生成。" in TSX
    assert "＋ 创建第一位员工" in TSX
    assert "bridge.onCreate()" in TSX
    chain = rule(".org-empty-chain")
    assert "justify-content:center" in chain


def test_real_capabilities_kept():
    # 真实数据/创建/编辑/空间选择/拖拽/管理动作桥接全保留
    for hook in ("bridge.onPick", "bridge.onCreate",
                 "bridge.onMoveEmployee", "bridge.onOrgAction",
                 "bridge.onIAction", "buildOrgTree",
                 "layoutOrganization", "chainOfCommand",
                 "ORG_ACTIONS", "I_ORG_ACTIONS"):
        assert hook in TSX, hook
    # 布局唯一权威仍在 org-layout，Flow 只渲染
    assert "from \"./org-layout\"" in FLOW
    assert "onNodeClick" in FLOW
    # 成员在负责人下方：布局层级判定未动（levelGap 纵向排布）
    layout = (ROOT / "frontend/src/workbench/org-layout.ts").read_text(
        encoding="utf-8")
    assert "height + g.levelGap" in layout


def test_i18n_and_built_chunks_registered():
    en = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                    .read_text(encoding="utf-8"))
    assert en.get("所有者 · 最终决定") == "Owner · final say"
    # 构建产物登记：org-flow chunk 含弱化署名样式与收拢高度，
    # secondary/index 含 Hughes 卡文案
    flow_js = (ROOT / "ui2-clean/assets/org-flow.js").read_text(
        encoding="utf-8", errors="ignore")
    assert "react-flow__attribution" in flow_js
    assert "hideAttribution" in flow_js
    assert "所有者 · 最终决定" in INDEX or "所有者" in (
        ROOT / "ui2-clean/assets/secondary-islands.js").read_text(
        encoding="utf-8", errors="ignore")
