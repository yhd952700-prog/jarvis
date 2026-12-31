"""Fix batch B guards (34-item 8,15,21,26,33, 2026-12-26).

8: global search one create entry, no dispatch/terminal/log
offered before any employee exists. 15: routine create/list
one entry (work routines tab); settings reminder card keeps
reminders + teach drafts only. 21: apps popover tab order
matches the capability page order. 26: settings folds one
topic one place (no backup/connection view rows duplicated
across folds). 33: duplicate echoes demoted (settings bot
routine line points at the one entry, no second form).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEARCH = (ROOT / "ui2-clean/assets/global-search.js").read_text(
    encoding="utf-8")
MENUS = (ROOT / "frontend/src/workbench/menus-island.tsx").read_text(
    encoding="utf-8")
CARDS = (ROOT / "frontend/src/workbench/cards-island.tsx").read_text(
    encoding="utf-8")
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(
    encoding="utf-8")


def test_8_search_one_create_no_unusable_actions():
    assert '"新建员工"' not in SEARCH
    assert '["创建员工"' in SEARCH
    # dispatch/terminal/log hidden until an employee exists
    assert "emps.length" in SEARCH
    for label in ('"派任务"', '"终端"', '"日志"'):
        assert label in SEARCH


def test_21_apps_popover_order_matches_page():
    pop = MENUS.split("mountAppsPop")[1]
    assert pop.index('"连接应用"') < pop.index('"技能"') \
        < pop.index('"工具"') < pop.index('"聊天渠道"')  # ci16 b10 rename


def test_15_routine_one_entry_settings_reminders_only():
    # settings reminder card no longer carries a routine form/list
    assert "rrCreateRoutine" not in CARDS
    assert 'kind="routine"' not in CARDS
    assert "<b>提醒</b>" in CARDS
    # settings bot group: one pointer line, no second form slot
    assert 'data-jc-card="reminder"' in SETTINGS
    assert 'onSimple("routines")' not in SETTINGS


def test_26_settings_folds_one_topic_one_place():
    # backup/connection view rows live in one fold only
    assert SETTINGS.count('["backup", "备份与恢复"') == 0
    assert SETTINGS.count('["connections", "连接中心"') == 0
    # fold subtitles no longer claim topics owned elsewhere
    assert "提醒、例行、通知、反馈、备份、治理与连接" not in SETTINGS


def test_33_echoes_demoted():
    # one create label in search, one routine entry pointer
    assert SEARCH.count("创建员工") == 1
    assert "去工作页例行" in SETTINGS
