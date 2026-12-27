"""深层窗口美化第五批守卫（台账 61/62/63/64/65/67/68/70/71/74，
2026-12-24）。

保险库三窗命名统一与详情行式、添加账号/连接 Key 与应用/连接
详情脚按钮等宽等高与结构化授权行、技能库/技能详情行式、
添加/编辑 MCP 按方式显字段、新建技能说明多行、启用确认危险色
与风险行、审批卡键高 44 与拒绝危险色与结构化空态。演示词清零
改未连接后端诚实标注。live 原后端调用不变，不删功能，
不改定版三区四入口与右区六键。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
MODAL = (WB / "modal-island.tsx").read_text(encoding="utf-8")
APPS = (WB / "apps-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_vault_form_reveal_use():
    # 61 标题命名统一、未连接诚实、生成强密码整行键
    assert '"编辑保险库条目" : "添加保险库条目"' in MODAL
    assert "未连接后端：不保存凭据明文，只留掩码条目在本机。" in MODAL
    assert "演示模式" not in MODAL
    assert 'className="btn-g jc-block-btn"' in MODAL
    assert ".modal .jc-block-btn{width:100%;min-height:var(--ctl)" in CSS
    assert ".modal .jf-select{max-width:none}" in CSS
    # 62 查看标题 + 详情行式 + 空态
    assert "<h3>查看保险库条目</h3>" in MODAL
    assert 'className="jc-detail-row"' in MODAL
    assert "还没有可查看的内容。" in MODAL
    assert ".jc-detail-row{display:flex" in CSS
    assert "min-height:var(--ctl)" in CSS
    # 63 使用标题、员工 aria、空员工诚实 + 禁用提交
    assert "<h3>申请使用保险库条目</h3>" in MODAL
    assert 'aria-label="员工"' in MODAL
    assert "先创建一位员工，再申请使用这条凭据。" in MODAL
    assert "disabled={busy || !snap.employees.length}" in MODAL
    # 宿主演示确认同名同式
    assert 'title:"查看保险库条目"' in INDEX
    assert 'title:"申请使用保险库条目"' in INDEX
    assert "演示条目已添加" not in INDEX


def test_apps_add_key_detail():
    # 64/65 脚按钮走 modal-foot 等宽等高，取消/关闭 btn-g
    assert '<div className="modal-foot">{acts}</div>' in APPS
    assert 'className="acts jc-card-acts"' not in APPS
    assert APPS.count('className="btn-g" onClick={() => bridge.onModalClose()}') == 2
    # 64 自定义 ID 只在选自定义时显、空间命名、Key 占位
    assert 'serviceId === "__custom"' in APPS
    assert "不绑空间（所有空间可见）" in APPS
    assert "未隔离" not in APPS
    assert 'placeholder="粘贴 Key"' in APPS
    assert "未连接后端：账号只留本机，不保存凭据。" in APPS
    # 65 应用详情结构化卡 + 连接详情状态/授权行式 + 整行保存键
    assert 'className="jc-detail-card"' in APPS
    assert "三级权限默认拒绝" in APPS
    assert 'className="jc-modal-h4"' in APPS
    assert APPS.count('className="btn-g jc-block-btn"') == 3
    assert "暂无空间授权。" in APPS
    assert "暂无员工授权（没勾选的员工不能用）。" in APPS
    # 宿主账号显示名走目录名、演示词清零（本段）
    assert "display_name:_cat?_cat[1]:svc" in INDEX
    assert "演示账号已添加" not in INDEX
    assert "演示裁定" not in INDEX
    assert 'spaceLabel:a.space_id?"已绑空间":"未绑空间"' in INDEX


def test_skills_detail_mcp_add_enable():
    # 67 脚按钮 modal-foot、技能/技能库详情行式与标题
    assert '<div className="modal-foot">{acts}</div>' in SKILLS
    assert 'className="acts jc-card-acts"' not in SKILLS
    assert '" · 技能库详情"' in SKILLS
    assert SKILLS.count('className="jc-detail-row"') >= 12
    assert "技能脚本不在此直接运行：首跑走审批" in SKILLS
    assert "安装后未启用，首跑须你批准。" in SKILLS
    # 68 按方式显命令/地址、名称不可改说明、空间命名
    assert 'transport === "stdio"' in SKILLS
    assert "名称是后端标识，不能修改。" in SKILLS
    assert "不绑空间（只有你能用）" in SKILLS
    assert "机主专用" not in SKILLS
    # ci8: fix J 未连接降噪后现行诚实文案 (本机留存+密钥走保险库)
    assert "服务只留本机。密钥不在此填写（走保险库/后端配置）。" in SKILLS
    # 70 说明多行 + 必填标记 + 未连接诚实
    assert '<textarea aria-label="说明" rows={3}' in SKILLS
    assert "<label>名称 *</label>" in SKILLS
    assert "技能只留本机，不保存到后端。" in SKILLS
    # 71 启用确认危险色 + 风险行
    assert SKILLS.count('className="btn-p ic-danger"') >= 3
    assert "确认后启用；脚本首跑仍须你批准。" in SKILLS
    # 宿主演示词清零（本段）
    for old in ("演示技能已新建", "演示服务已添加", "演示服务已编辑",
                "演示绑定完成", "演示模式无法验证"):
        assert old not in INDEX


def test_approval_card():
    # 74 键高 44、批准/拒绝等宽、拒绝危险色、结构化空态与说明行
    assert ".jc-appr .hd button{min-height:var(--ctl)}" in CSS
    assert ".jc-appr .appr-acts button{flex:1 1 0;min-width:0;min-height:var(--ctl)}" in CSS
    assert ".jc-appr .appr-acts button.appr-reject{border-color:var(--red);color:var(--red)" in CSS
    assert '["reject","拒绝","appr-reject"]' in INDEX
    assert "批准或拒绝后，后端记录并刷新列表。" in INDEX
    assert '"没有待审批":"待审批读不到"' in INDEX
    # live 原调用不变
    assert "JarvisAdapter.listWorkflowApprovals()" in INDEX
    assert "JarvisAdapter.approveApprovalCard" in INDEX
    assert "JarvisAdapter.rejectApprovalCard" in INDEX
