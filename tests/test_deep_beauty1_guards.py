"""深层窗口美化第一批守卫（台账 79/72/76/121/122/125/28/29/30/95，
2026-12-24）。

行可点进详情（演示/未连接诚实空态，不只弹 toast、不假数据）、
空间五卡空态与暖色、3D 总览列表暖色与诚实说明、工作页药丸
规格与日历暖色、任务看板/列表/表单、文件/成果空态与验证结论。
真实逻辑/审批/Space 隔离不变。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
TASK = (WB / "task-island.tsx").read_text(encoding="utf-8")
SKILLS = (WB / "skills-island.tsx").read_text(encoding="utf-8")
FILES = (WB / "files-island.tsx").read_text(encoding="utf-8")
ORG = (WB / "org-stage-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CSS = INDEX[INDEX.find("<style"):INDEX.find("</style>")]


def test_task_rows_open_detail_demo_and_board():
    # 79 列表行（演示也点）+ 看板卡标题都进详情，箭头暗示
    assert "cell: ({ row }) => snap.live ?" not in TASK
    assert TASK.count('className="work-task-open"') >= 2
    assert "onDetail={bridge.onDetail}" in TASK
    assert 'aria-label="任务详情"' in TASK
    assert 'aria-label="收起"' in TASK  # ci26 exact: task detail close label
    # 演示详情走本机真数据，诚实说明无步骤/验证
    assert "st.demoTasks.filter" in INDEX
    assert "没有执行步骤与验证结论" in TASK
    assert "onCloseDetail:function" in INDEX


def test_tool_and_builtin_detail():
    # 72 内置工具卡可点/键盘可达进 builtin-detail 结构化面
    assert 'kind: "builtin-detail"' in SKILLS
    assert "onBuiltinDetail" in SKILLS and "onBuiltinDetail:function" in INDEX
    assert "查看详情 ›" in SKILLS
    assert "后端未返回这个工具的说明" in SKILLS
    assert "未连接后端：这是本机内置目录" in SKILLS


def test_file_entry_detail():
    # 76 文件行可点进详情卡，演示诚实未上传
    assert 'data-wk-act","file-detail"' in INDEX
    assert 'act==="file-detail"' in INDEX
    assert "添加演示文件" not in INDEX
    assert "关闭详情" in INDEX


def test_space_cards_and_3d_warm():
    # 121 部门卡空态 + 标题字形 + 五卡等规格
    assert "这个空间还没有部门成员" in ORG
    assert 'className="sp-title"' in ORG
    assert ".sp-grid{align-items:stretch}" in CSS
    assert ".sp-grid .sp-card{min-height:100%}" in CSS
    # 121/122 亮蓝键归暖色，列表卡暖色 + 诚实说明
    assert "background:#4f7cff" not in INDEX
    assert "background:var(--amber-strong)" in INDEX
    assert "选一间具体空间进入它的 3D 办公室" in INDEX
    assert "不冒充已渲染" in INDEX
    assert "#1b2340" not in INDEX


def test_work_pills_calendar_warm():
    # 125 药丸统一高/圆角/选中，例行命名无定时任务残留
    assert ".work-tabs .chip{min-height:var(--ctl)" in CSS
    assert "border-radius:var(--rd-pill)" in CSS
    assert '["routines","例行"]' in INDEX
    # 定时任务残留清零由 design_tokens 命名守卫管（本批不新增）
    assert ".jc-cal .fc-button-primary:hover" in CSS
    assert ".jc-cal .fc-daygrid-day.fc-day-today" in CSS


def test_task_board_list_form():
    # 28 看板空态引导 / 29 列表空态 / 30 表单等宽
    assert "它会按状态出现在这块看板上" in TASK
    assert "换个状态筛选看看" in TASK
    # 产品三项统一派活: 任务页走 DispatchForm 单一权威(旧 work-form task-form 已删)
    assert "<DispatchForm" in TASK
    assert ".jc-dispatch-form" in CSS
    assert ".jc-table td{min-height:var(--ctl)}" in CSS


def test_files_results_panel():
    # 95 空态结构 + 成果名可点 + 一句话验证结论在位（原接入核实）
    assert '<NotConnectedState className="bc-note"' in FILES  # beauty4批2未连接单源,标题默认未连接后端
    assert "成果连接后显示在这里，不显示假成果。" in FILES
    assert 'title="还没有成果"' in FILES
    assert "查看成果" in FILES
    assert "<VerificationLine snap={snap.verification} />" in FILES
    assert "jcVerificationSnap" in INDEX
