"""浮层/左栏美化守卫（beauty-audit P1/P2 + 台账 2/9/11/37/86/93/
97/102/115/120/124，2026-12-24）。

形态锁：应用弹层统一图标+48 行高+选中浅底；通知空态居中；
全部空间面板选中勾+aria-expanded；五数未连接一行提示、待批卡
贴触发点/居中；顶栏四键等高、底栏图标等大、折叠键等大；
终端真入口+全局搜索终端/日志真路由（默认关诚实、逐命令审批
不绕）；右区日志无任务/未连接开诚实面不只 toast；验证结论
一行投影后端 verification 四态色标、无字段不渲染。
真实逻辑与后端调用不变，不假数据。
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
MENUS = (WB / "menus-island.tsx").read_text(encoding="utf-8")
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
NOTIFY = (WB / "notify-island.tsx").read_text(encoding="utf-8")
COMPUTER = (WB / "computer-island.tsx").read_text(encoding="utf-8")
STATE = (WB / "state-island.tsx").read_text(encoding="utf-8")
TASK = (WB / "task-island.tsx").read_text(encoding="utf-8")
CARDS = (WB / "cards-island.tsx").read_text(encoding="utf-8")
FILES = (WB / "files-island.tsx").read_text(encoding="utf-8")
ICONS = (WB / "icons.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]
SEARCH = (ROOT / "ui2-clean/assets/global-search.js").read_text(
    encoding="utf-8")
EN = json.loads((WB / "locales/en.json").read_text(encoding="utf-8"))


def rule(sel):
    m = re.search(re.escape(sel) + r"\{([^}]*)\}", CSS)
    assert m, sel
    return m.group(1)


def test_apps_pop_icons_row_height_selected_shallow():
    for icon in ("GridIcon", "ToolIcon", "SkillIcon", "TerminalIcon",
                 "LogIcon"):
        assert f"export function {icon}" in ICONS
    assert 'data-apps-key={key}' in MENUS
    assert "apps-pop-ico" in MENUS and "apps-pop-cur" in MENUS
    assert 'aria-current={bridge.current === key ? "page"' in MENUS
    btn = rule(".apps-pop button")
    assert "height:44px" in btn  # beauty5批23三弹层统一: apps行48->44(ctl档)
    assert "background:var(--surface-selected)" in rule(
        ".apps-pop button.on,.apps-pop button:focus-visible")
    ico = rule(".apps-pop-ico svg")
    assert "width:var(--sp-6)" in ico and "height:var(--sp-6)" in ico  # ci5别名合并: ico-lg=sp-6=24px
    # 宿主传当前视图，选中态是真状态不是装饰
    assert "mountAppsPop(appsPop,{current:mob?" in INDEX


def test_notify_empty_centered_and_panel_wider():
    assert "jc-nempty-ico" in NOTIFY
    assert "待审批、任务结果和提醒会出现在这里" in NOTIFY  # fix批D项10
    empty = rule(".jc-nempty")
    assert "flex-direction:column" in empty
    assert "align-items:center" in empty
    assert "justify-content:center" in empty
    assert "text-align:center" in empty
    # ci17: 基础规则224(三弹层统一) + 桌面/手机override320 exact双钉;
    # rule()首匹配会命中更早的body:not(.mobile) override, 故锚定行首基础规则
    base = re.search(r"(?m)^\.jc-npanel\{([^}]*)\}", CSS)
    assert base and "width:min(224px,calc(100vw - 28px))" in base.group(1)
    assert "body:not(.mobile) .jc-npanel{width:min(320px,calc(100vw - 28px))}" in CSS
    assert "body.mobile .jc-npanel{width:min(320px,calc(100vw - 28px))}" in CSS


def test_space_menu_visible_feedback():
    assert "jc-space-check" in MODAL
    assert 'aria-current={it.on ? "true"' in MODAL
    assert 'data-jc-space-menu' in INDEX
    assert 'btn.setAttribute("aria-expanded","true")' in INDEX
    assert '_sb.setAttribute("aria-expanded","false")' in INDEX
    assert 'id="spaceSel" aria-label="选择空间" aria-haspopup="menu" ' \
        'aria-expanded="false"' in INDEX
    # 选中项浅底仍在
    assert ".jc-space-item:hover,.jc-space-item.on{" \
        "background:var(--surface-selected)}" in CSS


def test_owner_summary_offline_one_line_and_appr_anchored():
    assert "os-offline" in INDEX
    assert "未连接只由连接条说一次" in INDEX  # fix批D项3
    off = rule(".owner-summary .os-offline")
    assert "display:flex" in off and "white-space:nowrap" in off
    # 连接态五格与点击直达保留
    assert 'data-owner-metric' in INDEX
    assert "os-grid" in INDEX
    # 待批卡贴触发点或居中，不再固定左下
    assert "function openAppr(anchor)" in INDEX
    assert "anchor.getBoundingClientRect()" in INDEX
    assert 'p.style.transform="translateX(-50%)"' in INDEX
    assert 'go(b.getAttribute("data-owner-metric"),b)' in INDEX
    appr_empty = rule(".jc-appr .appr-empty")
    assert "justify-content:center" in appr_empty
    assert "text-align:center" in appr_empty


def test_top_bottom_bars_equal_size():
    top = rule(".side-head .space-sel,.ph-head .space-sel,"
               ".side-head .jc-search-btn,.ph-head .jc-search-btn,"
               ".side-head #rosterCollapseBtn,"
               ".side-head .create-plus,.ph-head .create-plus")
    assert "height:40px" in top and "border-radius:var(--rd-12)" in top  # beauty5批2 Hughes定版: 顶栏四键44->40等高
    foot_img = rule(".side-foot .side-brand img,.ph-foot .ph-brand img")
    assert "width:24px" in foot_img and "height:24px" in foot_img
    foot_svg = rule(".side-foot .jc-bell svg,.side-foot .apps-grid svg,"
                    ".ph-foot .jc-bell svg,.ph-foot .apps-grid svg")
    assert "width:var(--sp-6)" in foot_svg and "height:var(--sp-6)" in foot_svg  # ci5别名合并 =24px


def test_terminal_entry_and_search_routing_honest():
    assert "data-jc-term-entry" in COMPUTER
    assert "未启用 · 后端开关默认关" in COMPUTER
    # ci8: fix J 降噪后终端未连接诚实态 (入口连接后可用+展开明示)
    assert "连接后可用" in COMPUTER
    assert 'title="终端未连接"' in COMPUTER
    assert "JARVIS_BOT_TERMINAL_ENABLED 默认关" in COMPUTER
    # 逐命令审批通道不变：提交/批准后执行仍走 term-cmd/term-exec
    assert 'bridge.onAction("term-cmd", cmd)' in COMPUTER
    assert 'bridge.onAction("term-exec", cmd +' in COMPUTER
    # 终端面单权威：TerminalView 只渲染一处（入口展开面）
    assert COMPUTER.count("<TerminalView") == 1
    assert "window.jcOpenTerminalPanel=function()" in INDEX
    assert "window.jcOpenLogPanel=function()" in INDEX
    assert '["终端","电脑区终端 · 每命令逐条审批"' in SEARCH
    assert '["日志","当前任务回放日志"' in SEARCH
    assert "jcOpenTerminalPanel" in SEARCH
    assert "jcOpenLogPanel" in SEARCH


def test_log_honest_panel_not_toast_only():
    assert 'kind!=="log"' in INDEX
    assert "日志未连接：连接后端后" in INDEX
    assert "暂无任务可回放日志。派任务后" in INDEX
    assert 'toast("暂无任务可回放日志。")' not in INDEX
    # 有任务仍真回放
    assert "A.replayTask(taskId(cur2))" in INDEX


def test_verification_line_projection_four_states():
    assert "export function VerificationLine" in STATE
    for st in ("verified_pass", "verification_failed",
               "insufficient_evidence", "unverified"):
        assert st in STATE
        assert f".jc-verify-{st} .jc-verify-badge" in CSS
    # 无字段不渲染、不假造
    assert "if (!snap || !snap.sentence || !snap.label) return null" in STATE
    assert "依据计数" in STATE
    # 任务详情 / 右区任务卡 / 成果卡顶部接入
    assert "<VerificationLine snap={snap.detail.verification} />" in TASK
    assert "<VerificationLine snap={snap.verification} />" in CARDS
    assert "<VerificationLine snap={snap.verification} />" in FILES
    # 宿主只透传后端字段
    assert "window.jcVerificationSnap=function(v)" in INDEX
    assert "jcVerificationSnap(c.detail&&c.detail.verification)" in INDEX
    assert "st.detail.verification" in INDEX


def test_new_copy_i18n_registered():
    for k in ("依据计数", "待审批、任务结果和提醒会出现在这里",
              "会话进行中 · 每命令逐条审批",
              "已启用 · 每命令逐条审批",
              "未启用 · 后端开关默认关",
              "搜索员工、对话、任务、设置、终端、日志",
              "电脑区终端 · 每命令逐条审批", "当前任务回放日志"):
        assert k in EN, k
