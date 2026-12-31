"""H3 员工详情抽屉高级六组真实配置行（静态契约）。

覆盖：
- bc-drawer 从 advanced_config 真值（advCfgOf 归一）渲染六组，
  每组带 data-adv-group 标记，桌面/手机共用同一 openDrawer；
- 配置来源明示后端真值/本地/后端未提供，不把默认结构冒充真值；
- 六组关键行齐全（职责/记忆开关/工具/保留边界/通知/预算），
  编辑仍走既有 openEdit，抽屉本身只读。
- o 批重锁现行裁定文案：归属空间（5b0d8406 公司->空间改名）、
  3 Skills 与应用（d64b70fc）、工具类别(配置意图)行改名「工具」
  且 catTxt 数据保留、Permission/Approval 抽屉行改名权限/审批、
  月 Token 软上限抽屉行改名月额度软上限（ecd6fc9c 抽屉简化；
  英文/原名保留在编辑表单）、协作边界「只同空间，禁跨空间」
  保留在编辑表单 label。旧文案须不在位，防回退。
"""

from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
# 六组渲染迁 profile island（懒加载 secondary chunk 编译产物）：
# 源码断言行/组结构，运行时 chunk 断言标题真在位，宿主只留桥。
PROFILE = (ROOT / "frontend/src/workbench/profile-island.tsx").read_text(
    encoding="utf-8")
SECONDARY = (ROOT / "ui2-workbench" / "assets" /
             "secondary-islands.js").read_text(encoding="utf-8")


def test_drawer_renders_six_groups_from_advanced_config():
    # advGroupsHTML 退役，六组由 profile island Group 组件渲染，
    # 数据仍经 advCfgOf 归一 advanced_config 真值。
    assert "function advCfgOf(e: ProfileData)" in PROFILE
    assert "const c = advCfgOf(data);" in PROFILE
    assert "advGroupsHTML" not in INDEX + SECONDARY
    for n, title in (
        (1, "1 身份组织"),
        (2, "2 模型与记忆"),
        (3, "3 技能与应用"),
        (4, "4 安全与审批"),
        (5, "5 协作与通知"),
        (6, "6 预算与限制"),
    ):
        assert f'<Group n={{{n}}} title="{title}">' in PROFILE, title
        assert title in SECONDARY, title  # 运行时 chunk 真在位
    assert 'data-adv-group={n}' in PROFILE
    assert "data-adv-group" in SECONDARY


def test_drawer_source_honesty():
    assert "后端 advanced_config 真值" in INDEX
    assert "后端未提供高级配置" in INDEX
    assert "非后端真值" in INDEX


def test_drawer_group_rows_complete():
    # 抽屉现行行（Row k= 锚定，防同名文案在别处冒充抽屉行在位）
    # CEO 汇报链定版（e1136fddd）：旧「协作角色」行退役，身份组现行
    # 身份/岗位/汇报对象/汇报链四行，归属空间 CEO 显示全部空间。
    for label in (
        '<Row k="职责"', '<Row k="身份"', '<Row k="岗位"',
        '<Row k="汇报对象"', '<Row k="汇报链"', '<Row k="归属空间"',
        '<Row k="记忆开关"', '<Row k="技能"', '<Row k="连接应用"',
        '<Row k="插件 / 扩展"', '<Row k="工具" v={catTxt} />',
        '<Row k="权限"', '<Row k="审批"', '<Row k="保留边界"',
        '<Row k="协作范围"', '<Row k="通知"', '<Row k="月预算"',
        '<Row k="月额度软上限"', '<Row k="模型资源说明"', "软提醒不中断",
    ):
        assert label in PROFILE, label
    # 编辑表单现行中文标签（英文原名退役，字段 id 保留）与协作边界
    for label in (
        "权限（它能做什么）", 'id="fPermProfile"',
        "审批（做之前要不要等你批准）", 'id="fApproval"',
        "月 Token 软上限", "配置生效", "协作范围（只同空间，禁跨空间）",
    ):
        assert label in PROFILE, label
    # 旧裁定前文案不得回退（宿主+源码+运行时 chunk 全查）
    for stale in (
        "归属公司", "3 Skills 与工具", "3 Skills 与应用",
        "工具类别(配置意图)", "只同 Space,禁跨公司",
    ):
        assert stale not in INDEX + PROFILE + SECONDARY, stale


def test_drawer_edit_path_unchanged():
    # 资料页迁 profile island：宿主 openEdit/openDrawer 只开只读
    # view，编辑按钮在 island 内切 edit 模式，保存经桥 onSave 回
    # 宿主 saveProfile（不另造保存路径）。
    assert 'window.openEdit=function(id){openProfile(id,"view")};' in INDEX
    assert 'window.openDrawer=function(e){if(e)openProfile(e.id,"view")};' in INDEX
    assert 'function openEditForm(id){openProfile(id,"edit")}' in INDEX
    assert "mountProfileIsland(modal,{" in INDEX
    assert "onSave:form=>saveProfile(emp(id)||e,form)," in INDEX
    # island 内：view 编辑按钮唯一进表单入口，保存走 bridge.onSave
    assert '<button type="button" className="btn-p" onClick={onEdit}>编辑</button>' in PROFILE
    assert "const updated = await bridge.onSave(buildForm(data, f));" in PROFILE
    assert '"保存修改"' in PROFILE
    # 入口仍同走资料页：桌面顶栏「员工资料」DOM 按钮 + 手机
    # mobile-island chip 经桥 onProfile，均真开 openDrawer。
    assert 'b.textContent="员工资料"' in INDEX
    assert "b.onclick=()=>openDrawer(e)" in INDEX
    # ci-da: toast 文案已收进 JCOPY 注册表，入口走
    # JCOPY.createFirstEmployee，注册表值仍须逐字为原文案。
    assert ('onProfile:()=>{const e=emp(sel);if(e)openDrawer(e);'
            'else toast(JCOPY.createFirstEmployee)}') in INDEX
    assert '"createFirstEmployee":"先创建第一位员工"' in INDEX
    mobile = (ROOT / "frontend/src/workbench/mobile-island.tsx").read_text(
        encoding="utf-8")
    assert 'onClick={() => bridge.onProfile()}>员工资料</button>' in mobile
    # 旧抽屉编辑标记不得回潮成第二编辑入口
    assert 'data-bc="edit"' not in INDEX
    assert "openEdit(drawerEmp.id)" not in INDEX
