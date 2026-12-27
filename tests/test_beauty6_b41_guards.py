"""beauty6-b41: per-experience polish guards."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOST = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8", errors="ignore")
ISLANDS = (ROOT / "frontend/src/workbench/islands.tsx").read_text(encoding="utf-8")
SETTINGS = (ROOT / "frontend/src/workbench/settings-island.tsx").read_text(encoding="utf-8")
NOTIFY = (ROOT / "frontend/src/workbench/notify-island.tsx").read_text(encoding="utf-8")


def test_toast_same_root_suppressed_when_banner():
    assert 't.indexOf("还没连上")>=0' in HOST
    assert 'getElementById("liveBanner")' in HOST


def test_breadcrumb_only_prev_and_current():
    assert 'var PARENTS={calendar:"work-tasks"}' in HOST  # ci22 b80 logical parent only


def test_welcome_steps_equal_nowrap():
    assert "派第一个任务（先创建 CEO）" not in ISLANDS
    assert ".empty-steps .empty-step-link" in HOST
    assert "white-space:nowrap" in HOST


def test_money_plain_language():
    assert '<Line t="花费去向"' in SETTINGS
    assert '<Line t="成本路由"' not in SETTINGS


def test_notify_foot_collapses_when_all_unconnected():
    assert "推送、语音、本地小模型和拍照识字的状态连上后显示" in NOTIFY
    assert "anyOk" in NOTIFY


def test_owner_card_full_width():
    assert ".org-owner{width:100%" in HOST
