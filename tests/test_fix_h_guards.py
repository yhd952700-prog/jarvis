"""Fix batch H guards (34-item 24/25/27, 2026-12-26).

24: theme description never mentioned follow-system.
25: notify row buttons were search/notify-centre, misplaced;
    real switches are per-employee (advanced config), so the
    row explains that and goes to employee settings.
27: usage soft reminder ($20/month language) sat beside the
    approved spend caps ($5/employee/day + $1/task, verified
    in src/ai/budget.py DEFAULT_LIMITS) shown nowhere; the
    soft card now states both, caps unchanged.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")
USAGE = (ROOT / "frontend/src/workbench/model-usage-island.tsx").read_text(
    encoding="utf-8")
EN = json.loads((ROOT / "frontend/src/workbench/locales/en.json")
                .read_text(encoding="utf-8"))


def test_24_theme_desc_mentions_follow_system():
    assert "默认跟随系统自动切换，也可固定浅色或深色" in SETTINGS  # b84 default-system
    assert "浅色为默认形态，深色为可选外观" not in SETTINGS
    assert EN["默认跟随系统自动切换，也可固定浅色或深色"]


def test_25_notify_row_real_settings_no_misplaced_buttons():
    i = SETTINGS.find('t="通知提醒"')
    row = SETTINGS[i:i + 500]
    assert "每位员工单独开关" in row
    assert 'onGroup("bot")' in row
    assert "员工设置" in row
    assert 'onSimple("search")' not in row
    assert 'onSimple("notify")' not in row
    assert any("每位员工单独开关" in k for k in EN)


def test_27_budget_languages_unified_caps_shown():
    assert "每位员工每天 $5、每个任务 $1" in USAGE
    assert "只是提醒" in USAGE
    # caps are the verified backend defaults, not invented copy
    budget = (ROOT / "src/ai/budget.py").read_text(encoding="utf-8")
    assert '"employee_cost_limit_per_day": 5.0' in budget
    assert '"task_cost_limit": 1.0' in budget
    assert any("每位员工每天" in k for k in EN)
