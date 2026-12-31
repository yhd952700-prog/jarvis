"""深层窗口美化第八批守卫（台账 43/59/78/108/109/110/112/
114/116/126，2026-12-24）。

头像裁剪错误可见、日志空态结构化、提醒例行空态与空输入禁用、
下拉选项行44与搜索空态、分段选中加粗、双横幅kind令牌/键44/
叠放下移、回收站展开aria与未连接诚实、应用展开字段网格与危险
色、右区折叠键44、办公室必填标记与选具体空间提示。live 原后端
调用不变，不删功能，不改定版三区四入口与右区六键。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
AVATAR = (WB / "avatar-editor.tsx").read_text(encoding="utf-8")
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
CARDS = (WB / "cards-island.tsx").read_text(encoding="utf-8")
FORM = (WB / "form-island.tsx").read_text(encoding="utf-8")
STATE = (WB / "state-island.tsx").read_text(encoding="utf-8")
ORG = (WB / "org-stage-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_avatar_and_log():
    # 43 裁剪错误走可见错误面（mh-note 被 display:none 吞掉）
    assert 'className="jc-modal-err" role="alert">{err}' in AVATAR
    assert 'className="mh-note" role="alert"' not in AVATAR
    # 59 日志空态结构化、纯文本行归令牌类、无内联字号
    assert '<p className="jc-empty-line">{snap.emptyText}</p>' in MODAL
    assert 'className="jc-log-plain"' in MODAL
    assert "fontSize: 12.5" not in MODAL
    assert ".jc-log-plain{white-space:pre-wrap" in CSS


def test_reminder_and_trash():
    # 78 空态结构化文案、空输入禁用新建
    assert "暂无提醒，在上方写一句就能新建。" in CARDS
    assert "暂无例行，在上方填名字、时间和要做的事就能新建。" in CARDS
    assert 'disabled={!(vals.reminderText ?? "").trim()}' in CARDS
    # 例行新建已迁工作页例行面，提醒卡只留提醒新建+示教草案，不再有 routineAction
    assert "routineAction" not in CARDS
    assert "例行在工作页例行里管" in CARDS
    # 112 回收站展开 aria、未连接诚实（不冒充后端真列表为空）
    assert "aria-expanded={!!(trash && trash.open)}" in CARDS
    assert "还没连接后端：回收站连接后显示真实列表" in CARDS
    assert "回收站是空的（后端真列表为空）" not in CARDS


def test_select_and_segmented():
    # 108 选项行44、弹层圆角16、set-sel 归 ctl、搜索空态人话
    assert ".jf-select-item{min-height:var(--ctl)" in CSS
    assert ".jf-select-content{border-radius:var(--rd-16)}" in CSS
    assert ".jf-select.set-sel{height:var(--ctl)}" in CSS
    assert "没有找到匹配项，换个关键词试试" in FORM
    # 109 分段选中加粗 + 焦点环（键高44原在位）
    assert ".comp-scope button.on{font-weight:var(--fw-bold)}" in CSS
    assert ".comp-scope button:focus-visible" in CSS
    assert ".comp-scope button{flex:1;min-height:var(--ctl)" in CSS


def test_banner_and_comp_toggle():
    # 110 kind 令牌、键44、手机圆角16、双横幅叠放实测下移
    assert "#liveBanner.bad,#pwaBanner.bad{border:1px solid var(--red)" in CSS  # ci5别名合并 kind-error=red
    assert "#liveBanner.ok,#pwaBanner.ok{border:1px solid var(--green)" in CSS  # ci5别名合并 kind-done=green
    assert "#liveBanner button,#pwaBanner button{min-height:var(--ctl)" in CSS
    assert "body.mobile #liveBanner,body.mobile #pwaBanner{border-radius:var(--rd-16)}" in CSS
    assert "16 + pwa.offsetHeight + 8" in STATE
    assert "演示模式：语音未连接后端" not in INDEX
    # 116 右区折叠键44与左栏对称、焦点环
    assert ".comp-toggle{position:static;width:auto;height:var(--ctl);min-height:var(--ctl)" in CSS  # ci55 pill toggle, 44 held
    assert ".comp-toggle:focus-visible" in CSS
    assert 'id="compToggleBtn"' in INDEX
    assert 'aria-expanded' in INDEX


def test_apps_extra_and_office():
    # 114 字段网格两列/手机一列、标签块式、控件44、展开箭头、危险色
    assert "#appsExtra .grid2,#phAppsExtra .grid2{grid-template-columns:1fr 1fr" in CSS
    assert "body.mobile #appsExtra .grid2,body.mobile #phAppsExtra .grid2{grid-template-columns:1fr}" in CSS
    assert "#appsExtra .grid2 label,#phAppsExtra .grid2 label{display:block" in CSS
    assert ".adv-group>summary::after" in CSS
    assert ".adv-group[open]>summary::after{transform:rotate(90deg)}" in CSS
    assert '"chip chip-danger":"chip"' in INDEX
    # 126 3D 字样、选具体空间提示、必填标记
    assert 'title="空间办公室管理"' in ORG
    assert "先选一个具体空间（全部空间不能执行），移除与删除类动作执行前先确认。" in ORG
    assert "必须选一个具体空间，全部空间不能执行这一步。" in ORG
    assert ORG.count('className="jc-adv-req"') >= 4
    assert ".jc-adv-req{color:var(--red)" in CSS
