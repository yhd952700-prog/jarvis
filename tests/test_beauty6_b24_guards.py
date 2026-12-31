"""Beauty6 b24: Hughes定版 checklist + first page audit batch.

Design spec 20 blocks + 22 questions + 24 methods + backend-wiring
10 categories land as the finalized coverage checklist; work/org/
calendar audited for logic/beauty/placement/symmetry, shape
unchanged. Fixes measured asymmetry: calendar date title 28px
(FullCalendar default overrode fs token), org management panels
left-aligned vs centered owner/guide column, work empty-state card
narrow-centered vs full-width approval card.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b24_checklist_finalized():
    for marker in ("设计规范二十块", "二十四查法", "前后端接通十类",
                   "二十二问", "使用者旅程", "像素级",
                   "已接通", "只有入口", "没体现", "死键"):
        assert marker in CHECKLIST, marker
    for block in ("字", "色", "距", "形", "图标", "动", "声", "触",
                  "文案", "无障碍", "布局", "层级", "状态样式",
                  "表单样式", "表格样式", "图表样式", "图片样式",
                  "滚动样式", "吉祥物规范", "品牌规范"):
        assert block in CHECKLIST, block
    for method in ("真点法", "横比法", "状态矩阵法", "使用者旅程法",
                   "死键爬虫法", "重复扫描法", "计数对账法", "真数据法",
                   "断网法", "刷新法", "键盘法", "缩放法",
                   "右键悬停拖拽法", "删除恢复法", "打印导出法",
                   "通知法", "长开法", "权限法", "新手老手法",
                   "搜索法", "时间法", "回归法", "分离法",
                   "截图定版法"):
        assert method in CHECKLIST, method
    for cat in ("请求类", "回显类", "保存类", "错误类", "权限类",
                "实时类", "文件类", "账号类", "钱类", "任务类"):
        assert cat in CHECKLIST, cat


def test_b24_first_batch_audit_recorded():
    for marker in ("b24", "工作页", "组织页", "日历页", "对称"):
        assert marker in CHECKLIST, marker


def test_b24_symmetry_fixes():
    assert ".jc-cal .fc .fc-toolbar-title{font-size:var(--fs-20)}" in INDEX  # ci55 important removed, exact10 held
    assert "details.jc-adv-org{margin-left:auto;margin-right:auto}" in INDEX
    assert "#view-work .empty-state{max-width:none}" in INDEX
