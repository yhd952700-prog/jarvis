"""第五轮美化批4守卫：手机nav四面可达面钉住（派任务/通知/应用/空间）。

批3 labels 手机 navfail4 根因是 crawl 顺序（日历页签无派任务、
工作页内主壳 chrome 隐藏），非 UI 缺面。本守卫钉住四面入口在
源码中存在，crawl 顺序修复在 programme/fullreg/crawl.py。
"""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MOBILE = (ROOT / "frontend/src/workbench/mobile-island.tsx").read_text(encoding="utf-8")
TASK = (ROOT / "frontend/src/workbench/task-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")

def test_mobile_nav_surfaces_present():
    assert 'aria-label="选择空间"' in MOBILE
    assert 'aria-label="通知"' in MOBILE
    assert 'aria-label="连接应用、技能与聊天工具"' in MOBILE  # batch B: tab order apps/skills/tools
    # 手机菜单五项含日历直达与工作（回主壳路径 phShow work->chat）
    for label in ["工作", "日历", "组织架构", "连接模型", "设置"]:
        assert f'"{label}"' in MOBILE
    assert 'if(v==="work")v="chat"' in INDEX

def test_dispatch_form_on_tasks_tab():
    assert 'submitLabel="派任务"' in TASK
