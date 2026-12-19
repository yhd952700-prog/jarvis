"""Five-upstream line B wiring tests.

Paperclip ``budget_policy`` read-only view on ``a2a.bot_cap_status``
was deleted in core-fusion B (soft evaluation + true alert/approval
live in config_consumption; see test_paperclip_budget_core.py).
OpenMausBot ``admin_scope`` -> desktop tray approvals-queue polling
(403 latch), flag default OFF.
"""

from __future__ import annotations

import pytest

from src.desktop import tray_state
from src.gateway import a2a
from src.integrations.openmausbot import admin_scope

BUDGET_ENV = "JARVIS_PAPERCLIP_BUDGET_ENABLED"
ADMIN_ENV = "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"


def _summary(cost, unknown=None):
    return {
        "bot_id": "bot-1",
        "month": "2026-12",
        "calls": 3,
        "tokens_in": 10,
        "tokens_out": 5,
        "total_tokens": 15,
        "cost": cost,
        "cost_complete": cost is not None,
        "unknown_models": unknown or [],
        "message": "",
        "by_model": {},
        "note": "",
    }


@pytest.fixture
def capped_bot(monkeypatch):
    monkeypatch.setattr(
        a2a, "load_state", lambda: {"caps": {"bot-1": {"cap_usd": 10.0}}}
    )
    return monkeypatch


# ------------------------------------------------------------------ #
# Paperclip budget_policy: read-only view deleted (core-fusion B);
# soft evaluation lives in config_consumption.check_budget_alert.
# bot_cap_status only reports the user-set monthly cap判定.
# ------------------------------------------------------------------ #
def test_budget_no_readonly_view_cap_judgement_unchanged(capped_bot):
    capped_bot.delenv(BUDGET_ENV, raising=False)
    capped_bot.setattr(a2a, "bot_usage_summary", lambda *a, **k: _summary(9.0))
    status = a2a.bot_cap_status("bot-1")
    assert "budget_policy" not in status
    assert status["warning"] is True
    assert status["capped"] is False
    assert not hasattr(a2a, "_paperclip_budget_view")


def test_budget_over_cap_still_no_readonly_view(capped_bot):
    capped_bot.setenv(BUDGET_ENV, "1")
    capped_bot.setattr(a2a, "bot_usage_summary", lambda *a, **k: _summary(25.0))
    status = a2a.bot_cap_status("bot-1")
    assert "budget_policy" not in status
    assert status["capped"] is True


def test_budget_unknown_cost_not_capped(capped_bot):
    capped_bot.setenv(BUDGET_ENV, "1")
    capped_bot.setattr(
        a2a, "bot_usage_summary", lambda *a, **k: _summary(None, ["mystery"])
    )
    status = a2a.bot_cap_status("bot-1")
    assert "budget_policy" not in status  # 不拿 0 充数
    assert status["capped"] is False


def test_budget_no_cap_no_view(monkeypatch):
    monkeypatch.setenv(BUDGET_ENV, "1")
    monkeypatch.setattr(a2a, "load_state", lambda: {"caps": {}})
    monkeypatch.setattr(a2a, "bot_usage_summary", lambda *a, **k: _summary(9.0))
    assert "budget_policy" not in a2a.bot_cap_status("bot-1")


# ------------------------------------------------------------------ #
# OpenMausBot admin_scope -> tray approvals polling
# ------------------------------------------------------------------ #
def _fake_api(calls, approval_status):
    def request(base, path, token, **kwargs):
        calls.append(path)
        if path == "/v1/goals":
            return 200, {"goals": []}
        if path == "/v1/employees":
            return 200, {"agents": [], "employee_count": 0}
        if path == tray_state.APPROVALS_PENDING_PATH:
            if approval_status == 200:
                return 200, {"count": 2}
            return approval_status, None
        return 404, None

    return request


@pytest.fixture(autouse=True)
def _reset_latch(monkeypatch):
    monkeypatch.setenv(ADMIN_ENV, "1")
    admin_scope.reset_refused_routes()
    yield
    monkeypatch.setenv(ADMIN_ENV, "1")  # 个别用例会关 flag， teardown 前恢复
    admin_scope.reset_refused_routes()


def test_admin_flag_off_asks_every_poll(monkeypatch):
    monkeypatch.setenv(ADMIN_ENV, "0")  # default ON since 2026-12-19
    calls: list[str] = []
    monkeypatch.setattr(tray_state, "_request_json", _fake_api(calls, 403))
    for _ in range(3):
        snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
        assert snap["pending_approvals"] is None
    assert calls.count(tray_state.APPROVALS_PENDING_PATH) == 3


def test_admin_flag_on_latches_403(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tray_state, "_request_json", _fake_api(calls, 403))
    for _ in range(3):
        snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
        assert snap["pending_approvals"] is None  # 语义不变：看不到≠没有
        assert snap["authenticated"] is True
    assert calls.count(tray_state.APPROVALS_PENDING_PATH) == 1


def test_admin_latch_scoped_to_token(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tray_state, "_request_json", _fake_api(calls, 403))
    tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
    tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
    # 换账号登录（令牌变）必须重新问，不能被旧会话闩锁挡住
    tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-b")
    assert calls.count(tray_state.APPROVALS_PENDING_PATH) == 2


def test_admin_non_403_not_latched(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tray_state, "_request_json", _fake_api(calls, 503))
    for _ in range(2):
        snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
        assert snap["pending_approvals"] is None
    assert calls.count(tray_state.APPROVALS_PENDING_PATH) == 2


def test_admin_200_still_reads_count(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(tray_state, "_request_json", _fake_api(calls, 200))
    snap = tray_state.fetch_snapshot("http://127.0.0.1:1", "tok-a")
    assert snap["pending_approvals"] == 2
