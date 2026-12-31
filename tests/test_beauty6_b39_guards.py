"""Beauty6 b39: per-page audit batch 14 (connect-model / settings /
permission / vault / usage re-audit), design-spec horizontal
compare, shape unchanged.

Measured before (desktop+mobile true-click menu -> models/settings
and settings tabs perm/vault/usage): h2 fs-24, set-line fs-15,
inputs/selects/keys 44px fs-14 aligned, overflow0 pageerror0,
no-backend 501 honest labels present. Asymmetries: (1) experiment
app-card status chip fs-12 (late .chip rule wins over fs-13 tier,
b28 channel-chip class) and chip position wraps to second line on
longer cards (row heights 78 vs 110, chip x varies); (2) models
advanced row provider-space select max-width 230px vs sibling
input 354px (all other rows 354/354); (3) mobile settings nav
search 207px + tab row overflow-x auto cuts permission tab in
half and hides vault/usage offscreen, desktop shows all five.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")


def test_b39_audit_batch_recorded():
    for marker in ("b39", "连接模型", "权限", "保险库", "用量"):
        assert marker in CHECKLIST, marker


def test_b39_experiment_chip_tier_and_position():
    assert ".cards .app-card:not(.jc-skill-card) .chip{font-size:var(--fs-13);margin-left:auto}" in INDEX


def test_b39_model_space_select_equal_width():
    assert ".jc-space-sel{max-width:none;flex:1 1 0;min-width:0;width:100%}" in INDEX


def test_b39_mobile_settings_nav_all_tabs_visible():
    assert "@media(max-width:760px){.set-nav{flex-wrap:wrap;overflow-x:visible}.set-nav .set-search{flex:1 1 100%}.set-nav .set-search input{width:100%}}" in INDEX


def test_b39_builtin_switches_default_on_persist():
    skills = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
        encoding="utf-8")
    assert "checked={it.on}" in skills
    assert "live && it.on" not in skills
    assert "jc-builtin-status" in skills
    assert "jc-builtin-detail" in skills
    assert "jarvis.builtin.off.v1" in INDEX
    assert "function jcBuiltinToggle" in INDEX
    assert ".jc-builtin-detail{min-width:104px;justify-content:center;margin-left:auto}" in INDEX
    assert ".jc-sk-q{flex:1 1 220px;min-width:0}" in INDEX


def test_b39_apps_all_shows_all_and_drive_button_unified():
    apps = (ROOT / "frontend/src/workbench/apps-island.tsx").read_text(
        encoding="utf-8")
    assert "已跳过（可恢复）" in apps
    assert "先不连</span>" not in apps
    # recommend is its own section, categories always render below
    assert "if(recOnly){" in INDEX
    assert "if(!recOnly){" not in INDEX


def test_b39_calendar_single_entry_and_channel_connect():
    assert '["calendar","日历"],["routines"' not in INDEX
    assert "jcChannelConnect" in INDEX
    assert "jc-chan-conn" in INDEX
    gen = (ROOT / "scripts/generate_catalogs.py").read_text(encoding="utf-8")
    assert "jc-chan-conn" in gen


def test_b39_calendar_month_grid_always():
    cal = (ROOT / "frontend/src/workbench/calendar-island.tsx").read_text(
        encoding="utf-8")
    assert 'initialView="dayGridMonth"' in cal
    # ci18: dateClick needs @fullcalendar/interaction (not a
    # dependency; prop was a type error + runtime no-op). Day
    # click is wired via the wrapper reading data-date instead.
    assert "dateClick" not in cal
    assert 'closest("[data-date]")' in cal
    assert 'closest(".fc-event")' in cal
    assert "当天日程" in cal
    assert "snap.events.length === 0 ?" not in cal


def test_b39_apps_all_not_sliced():
    assert "items.slice(0,6)" not in INDEX
