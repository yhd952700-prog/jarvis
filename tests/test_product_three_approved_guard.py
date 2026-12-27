"""Hughes 2026-12-26 产品三项批准守卫：日历一级直达、派活四路
合一（统一 DispatchForm）、单文件连接本机后端唯一入口。"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
FOUNDATION = (ROOT / "ui2-clean/foundation.inline.js").read_text(encoding="utf-8")


def _read(name):
    return (WB / name).read_text(encoding="utf-8")


def test_calendar_first_level_entry_both_ends():
    assert '{ view: "calendar", label: "日历" }' in _read("nav-island.tsx")  # ci22 b76 NAV sole authority
    assert '["calendar", "日历"]' in _read("mobile-island.tsx")
    assert "calendar:" in _read("icons.tsx")
    # 直达既有日历内页，不新增第二日历面
    assert 'JarvisWork.openTab("calendar")' in INDEX
    assert INDEX.count('openTab("calendar")') >= 2  # desktop + mobile


def test_dispatch_unified_form_single_authority():
    form = _read("form-island.tsx")
    assert form.count("export function DispatchForm") == 1
    assert "任务内容 *" in form and "派给谁 *" in form
    modal = _read("modal-island.tsx")
    task = _read("task-island.tsx")
    assert "<DispatchForm" in modal and "<DispatchForm" in task
    # 空间页只开统一表单，不再写本机假任务
    assert "jcOpenDispatch({spaceId:c.id" in INDEX
    assert "c.tasks.push({text:text" not in INDEX
    # 四入口同一任务创建
    assert "window.jcOpenDispatch=function" in INDEX
    assert "JarvisAdapter.assignTask(agentId,t)" in INDEX


def test_connect_local_backend_single_entry_loopback_only():
    for src in (FOUNDATION, INDEX):
        assert src.count("连接本机后端") >= 1
        assert "http://127.0.0.1:8080" in src
        assert "jc-connect-local" in src
    # 不自动连任意地址：入口只写回环 api 参数
    assert 'u.searchParams.set("api", "http://127.0.0.1:8080")' in FOUNDATION


def test_i18n_mirrors_new_copy():
    en = json.loads((WB / "locales/en.json").read_text(encoding="utf-8"))
    for key in ("日历", "派给谁", "连接本机后端", "所属空间"):
        assert en.get(key), key
