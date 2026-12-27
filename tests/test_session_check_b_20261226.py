"""Session-check-b guards (2026-12-26).

Session identity/shape judgement sole authority
``src/common/session_value.py``: automation sessions, terminal
sessions, device-session relay config and voice session agent
binding must never str()-ify garbage into a principal/session,
split a bare string into characters, accept NaN timeouts, or
crash on a corrupt stored config.
Registration: docs/SESSION-CHECK-B-20261226.md
"""
from __future__ import annotations

import json
import math

import pytest


def test_session_value_authority():
    from src.common.session_value import (
        device_id_or_none,
        principal_kind_or_unknown,
        secret_names_or_none,
        session_id_or_none,
        session_principal_or_none,
        session_timeout_or_none,
        stored_config_principal,
    )

    assert session_id_or_none(" term_abc-1.2:3 ") == "term_abc-1.2:3"
    # Chinese employee agent ids ("<员工名>-a0") are legitimate.
    assert session_id_or_none("审计成员-a0") == "审计成员-a0"
    assert session_id_or_none(["x"]) is None
    assert session_id_or_none("a b") is None
    assert session_id_or_none("a\nb") is None
    assert session_id_or_none("") is None
    assert session_id_or_none("x" * 129) is None
    assert session_principal_or_none("human:alice") == "alice"
    assert session_principal_or_none(["alice"]) is None
    assert session_principal_or_none("role:admin") is None
    assert principal_kind_or_unknown(" Human ") == "human"
    assert principal_kind_or_unknown(["human"]) == "unknown"
    assert principal_kind_or_unknown("a b") == "unknown"
    # Bare string is ONE secret name, never its characters.
    assert secret_names_or_none("API_KEY") == ["API_KEY"]
    assert secret_names_or_none(["A", "A", "B_2"]) == ["A", "B_2"]
    assert secret_names_or_none(["bad-name"]) is None
    assert secret_names_or_none([123]) is None
    assert secret_names_or_none(None) == []
    assert session_timeout_or_none(5, default=30.0, low=1.0, high=300.0) == 5.0
    assert session_timeout_or_none(float("nan"), default=30.0,
                                   low=1.0, high=300.0) is None
    assert session_timeout_or_none(True, default=30.0, low=1.0,
                                   high=300.0) is None
    assert session_timeout_or_none("5", default=30.0, low=1.0,
                                   high=300.0) is None
    assert session_timeout_or_none(10 ** 9, default=30.0, low=1.0,
                                   high=300.0) == 300.0
    assert device_id_or_none("dev-1234") == "dev-1234"
    assert device_id_or_none("ab") is None
    assert device_id_or_none("dev\n1234") is None
    # Corrupt stored relay config never crashes / never invents.
    assert stored_config_principal(["alice"]) is None
    assert stored_config_principal({"principal": ["alice"]}) is None
    assert stored_config_principal({"principal": "human:alice"}) == "alice"
    assert stored_config_principal(None) is None


def _automation_session(**over):
    from unittest.mock import MagicMock

    from src.automation.sessions import AutomationSession

    kwargs = dict(
        principal="alice", principal_kind="human",
        backend=MagicMock(), guard=MagicMock(), broker=MagicMock(),
        audit=MagicMock(), estop=MagicMock(),
    )
    kwargs.update(over)
    return AutomationSession(**kwargs)


def test_automation_session_identity_and_plan_shape():
    from src.automation.contracts import AutomationError, TargetScope
    from src.automation.sessions import AutomationSessionRegistry

    with pytest.raises((ValueError, AutomationError)):
        _automation_session(principal=["alice"])
    with pytest.raises((ValueError, AutomationError)):
        _automation_session(principal="")
    with pytest.raises((ValueError, AutomationError)):
        _automation_session(principal="role:admin")
    with pytest.raises((ValueError, AutomationError)):
        _automation_session(session_id=["x"])
    sess = _automation_session(principal_kind=["human"])
    assert sess.principal_kind == "unknown"
    sess.guard.tripped = False
    sess.estop.active = False
    with pytest.raises((ValueError, AutomationError)):
        sess.plan(["click"])
    with pytest.raises((ValueError, AutomationError)):
        sess.plan("click", target="screen")
    with pytest.raises((ValueError, AutomationError)):
        sess.plan("click", params=[("x", 1)])
    with pytest.raises((ValueError, AutomationError)):
        sess.plan("click", params={"x": object()})
    plan = sess.plan("click", target=TargetScope.SCREEN, params={"x": 1})
    assert plan.action == "click"
    # close/freeze always work; garbage reason is cleaned, not repr.
    assert sess.close(["done"]) is True
    assert sess.freeze_reason == ""

    registry = AutomationSessionRegistry()
    assert registry.get(["x"]) is None
    assert registry.get("x", principal=["alice"]) is None
    assert registry.close_all(principal=["alice"]) == 0
    assert registry.status(principal=["alice"])["sessions"] == []


def test_terminal_session_shape():
    from src.computer.terminal.service import (
        BotTerminalService,
        TerminalSessionNotFoundError,
    )

    captured = {}

    class _Store:
        def create_approval(self, **kwargs):
            captured.update(kwargs)
            return {"approval_id": "ap-test-1"}

    svc = BotTerminalService(
        workflow_store=_Store(),
        enabled=lambda: True,
        space_resolver=lambda bot: "space-1",
        approval_timeout_seconds=1800,
    )
    with pytest.raises(ValueError):
        svc.start_session(bot_key=["bot-1"])
    with pytest.raises(ValueError):
        svc.start_session(bot_key="bot-1", owner_account_id=["alice"])
    started = svc.start_session(bot_key="bot-1", owner_account_id="alice")
    sid = started["session_id"]
    assert svc.state(["bot-1"])["sessions"] == []
    with pytest.raises(TerminalSessionNotFoundError):
        svc.session_status("bot-1", [sid])
    with pytest.raises(ValueError):
        svc.run_command(bot_key="bot-1", session_id=sid,
                        command=["echo hi"])
    with pytest.raises(ValueError):
        svc.run_command(bot_key="bot-1", session_id=sid,
                        command="echo hi", timeout_seconds=float("nan"))
    with pytest.raises(ValueError):
        svc.run_command(bot_key="bot-1", session_id=sid,
                        command="echo hi", timeout_seconds=True)
    with pytest.raises(ValueError):
        svc.run_command(bot_key="bot-1", session_id=sid,
                        command="echo hi", secret_names=["bad-name"])
    # Bare secret name is one name reaching the approval gate
    # intact, never split into single characters.
    pending = svc.run_command(bot_key="bot-1", session_id=sid,
                              command="echo hi", secret_names="API_KEY")
    assert pending["status"] == "pending_approval"
    assert "API_KEY" in captured["operation"]
    assert "A,P,I" not in captured["operation"]
    with pytest.raises((ValueError, TypeError)):
        BotTerminalService(approval_timeout_seconds="abc")
    with pytest.raises((ValueError, TypeError)):
        BotTerminalService(approval_timeout_seconds=True)


def test_device_session_config_and_rate_history(tmp_path, monkeypatch):
    from src.gateway import device_sessions

    monkeypatch.setattr(device_sessions, "relay_dir", lambda: tmp_path)
    monkeypatch.setattr(device_sessions, "_root_principal", lambda: "rooty")
    (tmp_path / "lan_access.json").write_text(
        json.dumps(["alice"]), encoding="utf-8")
    assert device_sessions._device_principal() == "rooty"
    (tmp_path / "lan_access.json").write_text(
        json.dumps({"principal": ["alice"]}), encoding="utf-8")
    assert device_sessions._device_principal() == "rooty"
    (tmp_path / "lan_access.json").write_text(
        json.dumps({"principal": "human:alice"}), encoding="utf-8")
    assert device_sessions._device_principal() == "alice"

    device_sessions._issue_history.clear()
    assert device_sessions._rate_limited("dev-1") is False
    # Expired device entries are purged, history cannot grow forever.
    import time as _time

    from collections import deque as _deque

    device_sessions._issue_history["dev-old"] = _deque(
        [_time.time() - 3600])
    assert device_sessions._rate_limited("dev-2") is False
    assert "dev-old" not in device_sessions._issue_history
    device_sessions._issue_history.clear()


def test_voice_session_agent_binding_and_settings():
    from src.voice.session import VoiceSession

    with pytest.raises(ValueError):
        VoiceSession(agent_id=["bot-1"])
    with pytest.raises(ValueError):
        VoiceSession(agent_id="bot 1")
    sess = VoiceSession(agent_id="bot-1",
                        settings_fn=lambda: ["not-a-dict"])
    status = sess.status()
    assert status["duplex"]["interrupt_min_ms"] is None
    assert math.isfinite(status["state_seconds"])
