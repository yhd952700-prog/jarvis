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


def test_drawer_renders_six_groups_from_advanced_config():
    assert "function advGroupsHTML(e,row)" in INDEX
    assert "advCfgOf(e)" in INDEX
    assert "advGroupsHTML(e,row)" in INDEX
    for n, title in (
        (1, "1 身份组织"),
        (2, "2 模型与记忆"),
        (3, "3 Skills 与应用"),
        (4, "4 安全与审批"),
        (5, "5 协作与通知"),
        (6, "6 预算与限制"),
    ):
        assert title in INDEX, title
    assert 'data-adv-group="' in INDEX


def test_drawer_source_honesty():
    assert "后端 advanced_config 真值" in INDEX
    assert "后端未提供高级配置" in INDEX
    assert "非后端真值" in INDEX


def test_drawer_group_rows_complete():
    # 抽屉现行行（row 锚定，防同名文案在别处冒充抽屉行在位）
    for label in (
        'row("职责"', 'row("协作角色"', 'row("归属空间"', 'row("记忆开关"',
        'row("Skills"', 'row("连接应用"', 'row("插件 / 扩展"',
        'row("工具",esc(catTxt))',
        'row("权限"', 'row("审批"', 'row("保留边界"',
        'row("协作范围"', 'row("通知"', 'row("月预算"',
        'row("月额度软上限"', 'row("模型资源说明"', "软提醒不中断",
    ):
        assert label in INDEX, label
    # 编辑表单/详情页保留的原名与协作边界
    for label in (
        "Permission Profile", "Approval Policy", "月 Token 软上限",
        "配置生效", "协作范围（只同空间，禁跨空间）",
    ):
        assert label in INDEX, label
    # 旧裁定前文案不得回退
    for stale in (
        "归属公司", "3 Skills 与工具", "工具类别(配置意图)",
        "只同 Space,禁跨公司",
    ):
        assert stale not in INDEX, stale


def test_drawer_edit_path_unchanged():
    # 清理版等强重定向：旧抽屉 data-bc="edit"→openEdit(drawerEmp.id)
    # 已退役；现行员工资料页（window.openEdit 只读资料页）的「编辑」
    # 仍走既有 openEditForm→saveEdit 保存路径，不另造保存。资料页
    # 本体只读：编辑按钮是唯一进表单入口，id 经 esc2 转义后传入。
    profile = INDEX.split(
        "/* 员工资料页:只读资料+编辑按钮,危险操作折叠底部 */", 1)[1]
    profile = profile.split("</script>", 1)[0]
    assert "window.openEdit=function(id){" in profile
    assert ("'<button class=\"btn-p\" onclick=\"openEditForm(\\''"
            "+esc2(e.id)+'\\')\">编辑</button>'") in profile
    # 既有编辑表单/保存路径原样在位（未被资料页替代或旁路）
    assert "function openEditForm(id){const e=emp(id);if(!e)return;editing=id;" in INDEX
    assert '"保存修改","saveEdit()"' in INDEX
    # 入口仍同走资料页再进编辑：桌面顶栏「员工资料」DOM 按钮 +
    # 手机 phDetailBtn 均经 openDrawer(e)→openEdit(e.id)（B 组契约
    # 重锁），详情区修改资料直达 openEdit
    assert 'b.textContent="员工资料"' in INDEX
    assert "b.onclick=()=>openDrawer(e)" in INDEX
    assert ('$("#phDetailBtn").onclick=()=>{if(e)openDrawer(e);'
            'else toast("先创建第一位员工")}') in INDEX
    assert "window.openDrawer=function(e){if(e)window.openEdit(e.id)}" in INDEX
    assert '<button onclick="openEdit(\'${e.id}\')">修改资料</button>' in INDEX
    # 旧抽屉编辑标记不得回潮成第二编辑入口
    assert 'data-bc="edit"' not in INDEX
    assert "openEdit(drawerEmp.id)" not in INDEX
