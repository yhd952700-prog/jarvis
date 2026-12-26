"""深层窗口美化第六批守卫（台账 75/81/82/83/85/87/88/89/90/91，
2026-12-24）。

员工卡预览绿字降辅助色与演示词清零、消息顶栏键与药丸 44、头像
编辑脚等宽与删除危险色、快捷键行高与 kbd 规格、审批面板空态居中、
派活诚实说明与必填标记、会话面板首开竞态修复与删除危险色、聊天
面板关闭键 44 与 Esc 关闭、共享话题结构化空态、右区电脑 scope 键
44。live 原后端调用不变，不删功能，不改定版三区四入口与右区六键。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
ISLANDS = (WB / "islands.tsx").read_text(encoding="utf-8")
PROFILE = (WB / "profile-island.tsx").read_text(encoding="utf-8")
SESSION = (WB / "session-island.tsx").read_text(encoding="utf-8")
ROOM = (WB / "room-island.tsx").read_text(encoding="utf-8")
A11Y = (WB / "a11y.tsx").read_text(encoding="utf-8")
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
FORM = (WB / "form-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_bot_card_and_msg_keys():
    # 75 预览不再内联状态绿，CSS 归辅助色；演示词清零
    assert 'className="pv pv-st" style' not in ISLANDS
    assert ".bot .pv-st{color:var(--ink2)}" in CSS
    assert "演示模式" not in PROFILE
    assert "未连接后端：只保存选择，不真实放行。" in PROFILE
    # 81 顶右三键与会话药丸 44
    assert "#chatActs button{min-height:var(--ctl)}" in CSS
    assert ".chip.jc-tool-pill{min-height:var(--ctl)}" in CSS


def test_avatar_and_shortcuts():
    # 82 删除自定义头像危险色、脚等宽等高、随机一款成键
    assert 'className="chip chip-danger"' in PROFILE
    assert ".jc-avatar-editor .jc-avatar-actions .btn-g" in CSS
    assert "min-height:var(--ctl-modal)" in CSS
    assert ".modal .avshuffle{border:1px solid var(--line)" in CSS
    # 83 快捷键行 44、kbd 规格、Esc 说明含聊天面板
    assert ".jc-shortcuts>div{min-height:var(--ctl);align-items:center}" in CSS
    assert ".jc-shortcuts kbd{background:var(--panel)" in CSS
    assert "关闭菜单、弹窗、聊天面板、通知中心或搜索" in A11Y


def test_approval_and_dispatch():
    # 85 审批面板空态居中（键 44/拒绝危险色第五批已守）
    assert ".jc-appr .appr-empty{text-align:center}" in CSS
    assert ".jc-appr .hd button{min-height:var(--ctl)}" in CSS
    # 87 派活诚实说明 + 必填标记，脚等宽沿 modal-foot
    # 产品三项统一派活: 未连接不派出(旧本机假任务已删), 必填标记在 DispatchForm
    assert "未连接后端时不派出" in MODAL
    assert "<label>任务内容 *" in FORM


def test_session_chatpanel_room_comp():
    # 88 首开竞态：面板渲染 flushSync 后宿主再渲染会话岛
    assert "flushSync(() => root.render(" in SESSION
    assert 'className="jc-danger" disabled={snap.busy}' in SESSION
    assert ".jc-chat-panel .jc-sessions .row2 button.jc-danger{border-color:var(--red)" in CSS
    assert ".jc-sessions input{min-height:var(--ctl)}" in CSS
    # 89 关闭键 44 + Esc 关闭聊天面板
    assert 'className="jc-chat-panel-close"' in SESSION
    assert "button.jc-chat-panel-close{width:var(--ctl);height:var(--ctl)" in CSS
    assert "if(window.jcChatPanelClose)jcChatPanelClose();" in INDEX
    # 90 共享话题结构化空态 + 标题规格
    assert 'title="还没有共享话题"' in ROOM
    assert '<h4 className="jc-modal-h4">新建共享话题</h4>' in ROOM
    # 91 右区 scope 与全部任务键 44，六键不动
    assert ".comp-scope button{min-height:var(--ctl)}" in CSS
    assert ".bc-sec-head .bc-alltasks{min-height:var(--ctl)}" in CSS
    for key in ("暂停", "停止", "接管", "成果", "日志", "刷新"):
        assert key in INDEX
