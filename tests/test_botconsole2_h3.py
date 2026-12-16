"""H3 员工详情抽屉高级六组真实配置行（静态契约）。

覆盖：
- bc-drawer 从 advanced_config 真值（advCfgOf 归一）渲染六组，
  每组带 data-adv-group 标记，桌面/手机共用同一 openDrawer；
- 配置来源明示后端真值/本地/后端未提供，不把默认结构冒充真值；
- 六组关键行齐全（岗位说明/记忆开关/工具类别/保留边界/通知/预算），
  编辑仍走既有 openEdit，抽屉本身只读。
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
        (3, "3 Skills 与工具"),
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
    for label in (
        "岗位说明", "协作角色", "归属公司", "记忆开关", "工具类别(配置意图)",
        "Permission Profile", "Approval Policy", "保留边界",
        "协作范围", "通知", "月预算", "月 Token 软上限", "模型资源说明",
        "配置生效", "软提醒不中断", "只同 Space,禁跨公司",
    ):
        assert label in INDEX, label


def test_drawer_edit_path_unchanged():
    assert 'data-bc="edit"' in INDEX
    assert "openEdit(drawerEmp.id)" in INDEX
