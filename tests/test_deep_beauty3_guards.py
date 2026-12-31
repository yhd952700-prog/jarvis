"""深层窗口美化第三批守卫（台账 24/25/26/27/38/39/40/41/42/44，
2026-12-24）。

审批三面同源（设置待审批直达走 ownerSummary.openApprovals 单一
登记、任务页审批中心管理说明+演示诚实行）、主人画像/语音面板
未连接诚实行、主题时区下拉 ctl44、删除类键危险色、Living 舞台/
空间页员工命名与结构化空态、档案七组规格与危险区两面同式、
供应商卡内联 style 归令牌、ActionPanel 确认统一页内
inlineConfirm（危险色/默认聚焦取消）。live 原后端调用不变，
不删功能，不改定版三区四入口。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
SETTINGS = (WB / "settings-island.tsx").read_text(encoding="utf-8")
TASK = (WB / "task-island.tsx").read_text(encoding="utf-8")
ORG = (WB / "org-stage-island.tsx").read_text(encoding="utf-8")
PROFILE = (WB / "profile-island.tsx").read_text(encoding="utf-8")
CONNECT = (WB / "connect-island.tsx").read_text(encoding="utf-8")
HOST_SET = (ROOT / "ui2-clean/assets/host-settings.js").read_text(
    encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_approval_three_faces_single_source():
    # 24 设置权限组待审批直达 -> host 单一登记 openApprovals，不造第二路
    assert 'bridge.onSimple("approvals")' in SETTINGS
    assert "查看待审批" in SETTINGS
    assert 'act==="approvals"' in HOST_SET
    assert "JarvisClean.ownerSummary.openApprovals()" in HOST_SET
    assert INDEX.count('register("ownerSummary"') == 1
    # 任务页审批中心管理：说明行 + 演示未连接诚实行（live 面不变）
    assert 'title="审批中心管理"' in TASK
    assert "待批清单与左栏待审批同一口径" in TASK
    assert "还没连接后端：待审批清单" in TASK
    assert "G_TASK_ACTIONS" in TASK


def test_owner_voice_honest_rows_and_ctl():
    # 25/26 live 面板说明行 + 演示未连接诚实行
    assert 'title="主人隐私"' in SETTINGS  # W1 面板改名
    assert 't="主人画像与隐私"' in SETTINGS
    assert 'title="语音管理"' in SETTINGS
    assert 't="语音、声纹与唤醒"' in SETTINGS
    assert SETTINGS.count('<Tag t={COPY.unconnected} />') >= 5
    # 26 主题/时区下拉归 ctl44
    assert ".set-wrap .set-sel{min-height:var(--ctl)}" in CSS
    # 27 删除类键危险色
    assert 'btn("删除我的数据", "fdo", "mydata-delete", undefined, true)' \
        in SETTINGS
    assert "chip-danger" in SETTINGS and ".chip-danger{" in CSS
    assert "set-btn-danger" in SETTINGS and ".set-btn-danger{" in CSS


def test_stage_space_naming_and_rows():
    # 38 舞台员工命名 + 结构化空态标题
    assert "员工在工位活动" in ORG and "Bot 在工位" not in ORG
    assert 'title="这个空间还没有员工"' in ORG
    # 39 空间页文案/内联归类/键高
    assert "空间 · 员工在这里干活" in ORG
    assert "成员 Bot" not in ORG
    assert 'className="sp-empty"' in ORG and ".sp-empty{" in CSS
    assert ".sp-member{width:100%" in CSS
    assert ".sp-member{width:100%;background:none;border:0;cursor:pointer;text-align:left;font:inherit;color:inherit;min-height:var(--ctl)" in CSS
    assert ".sp-row input{min-height:var(--ctl)" in CSS
    # ci8: fix J/T 空间页副题收短为现行诚实文案 (en.json 已登记)
    assert "空间 · 员工在这里干活，部门分组、状态可见。" in ORG


def test_profile_groups_danger_and_tokens():
    # 40 七组规格 + 命名/标点/原型词清零
    assert ".bc-dgroup>summary{" in CSS
    assert "min-height:var(--ctl)" in CSS.split(".bc-dgroup>summary{")[1][:160]
    assert '<Row k="技能"' in PROFILE and '<Row k="Skills"' not in PROFILE
    assert "原型模式" not in PROFILE
    assert "已关闭:" not in PROFILE
    # 41/42 内联 style 清零、危险区两面同 danger-zone、空态标题
    assert "style={{" not in PROFILE
    assert PROFILE.count('className="danger-zone"') == 2
    assert PROFILE.count('className="dz-btns"') == 2
    assert ".danger-zone button{min-height:var(--ctl)" in CSS
    assert 'title="暂无精选记忆"' in PROFILE
    assert "chip chip-danger" in PROFILE


def test_connect_tokens_and_danger():
    # 44 内联字面量归令牌（仅剩动态状态色一处）
    assert CONNECT.count("style={{") == 1
    assert "style={{ color: p.stateColor" in CONNECT
    assert "gap: 8" not in CONNECT and "minHeight: 44" not in CONNECT
    assert 'className="jc-card-title"' in CONNECT
    assert ".jc-card-title{font-size:var(--fs-17)}" in CSS
    assert ".jc-space-sel{max-width:230px;min-height:var(--ctl)}" in CSS
    assert ".jc-model-row .chip{min-height:var(--ctl)}" in CSS
    assert "chip chip-danger" in CONNECT
    assert ".mh-actions .chip{min-height:var(--ctl)" in CSS
    assert ".adv-sub>summary" in CSS


def test_action_panel_confirm_unified():
    # 确认统一页内 inlineConfirm：危险色+默认聚焦取消在 modal 岛，
    # ActionPanel 不再走原生 window.confirm，缺失 fail-closed
    assert "window.confirm" not in ORG
    assert "inlineConfirm" in ORG
    modal = (WB / "modal-island.tsx").read_text(encoding="utf-8")
    assert 'initialFocus: snap.danger ? ".ic-cancel"' in modal
    assert "ic-danger" in modal
