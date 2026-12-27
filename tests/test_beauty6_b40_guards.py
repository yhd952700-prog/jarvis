"""Beauty6 b40: owner-eye continuation.

Hughes defects fixed: work menu opened calendar after visiting
calendar (work tab state residue), calendar page carried work tab
row, raw HTTP 501 text, push status capsule, status capsules
asymmetric/uncentred, backend-all long card not collapsible, apps
all-expanded, owner card plain.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
CHECKLIST = (ROOT / "docs/UI-COVERAGE-CHECKLIST-20261226.md").read_text(
    encoding="utf-8")
AUDIT = (ROOT / "docs/OWNER-EYE-AUDIT-20261227.md").read_text(
    encoding="utf-8")


def _src(name):
    return (ROOT / "frontend/src/workbench" / name).read_text(
        encoding="utf-8")


def test_b40_recorded():
    assert "b40" in CHECKLIST
    assert "b40" in AUDIT


def test_b40_work_menu_forces_tasks_calendar_no_work_tabs():
    assert INDEX.count('JarvisWork.openTab("tasks")') >= 2
    assert "__jcWorkNav" in INDEX
    assert 'if(st.tab==="calendar")return wkEl("div","work-tabs work-tabs-cal")' in INDEX
    assert ".work-tabs-cal{display:none}" in INDEX


def test_b40_501_human_text():
    assert 'http_501: "后端还没连上，这项暂时用不了，连上后重试"' in INDEX
    assert "后端返回 HTTP" not in INDEX
    assert "!/^http_\\d+$/.test(e.code)" in INDEX


def test_b40_status_badge_unified_design():
    assert "beauty6-b40 owner-eye" in INDEX
    assert ".set-state-badge::before" in INDEX
    assert ".set-state-badge.on::before" in INDEX
    assert ".set-state-badge.warn::before" in INDEX
    assert ".set-state-badge.err::before" in INDEX
    assert ".chip{text-align:center;justify-content:center}" in INDEX


def test_b40_push_human_and_disabled_reason():
    assert 'return ["未连接","后端还没连上，推送暂时开不了，连上后点右边开启。"]' in INDEX
    cards = _src("cards-island.tsx")
    assert "后端还没连上，连上后才能开启" in cards
    assert 'snap.label.indexOf("未接通")' in cards


def test_b40_backend_all_collapsible():
    settings = _src("settings-island.tsx")
    assert 'jc-backend-all' in settings
    assert settings.count("jc-backend-fold") == 8
    assert "8 项，点开看" in settings


def test_b40_apps_sections_collapsible_default_recommended():
    apps = _src("apps-island.tsx")
    assert "openSec" in apps
    assert 'sec.key === "__rec"' in apps
    assert "hidden={!secOpen(sec)}" in apps


def test_b40_owner_card_polish():
    assert ".org-owner-face{width:48px;height:48px;background:linear-gradient" in INDEX
    assert ".org-owner{border:1px solid var(--border-strong)" in INDEX


def test_b40_back_breadcrumb_esc():
    assert "jc-crumb-back" in INDEX
    assert "返回上一级" in INDEX
    assert "jcGoBack" in INDEX
    assert 'e.key!=="Escape"' in INDEX
