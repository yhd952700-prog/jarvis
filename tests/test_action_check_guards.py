"""Action-check guards (2026-12-26).

Registration: docs/ACTION-CHECK-20261226.md
Scope: automation action contracts (ActionRequest/ActionCapability/
ActionResult/Observation/WindowInfo/ElementInfo/ConfirmationTicket)
and desktop-control action models. Kernel ActionExecutor
(executor-check), tool executor (tool-check), host shell
(shell-check) and session identity/plan entry (session-check-b)
were not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_action_check_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit_store.db"))

import pytest  # noqa: E402


def test_request_and_capability_shapes_judged():
    from src.automation.contracts import (
        ActionCapability, ActionRequest, Reversibility, TargetScope,
    )

    # Exact enum strings normalize; garbage refuses, never crashes
    # later in fingerprint()/to_dict() or repr-rides into them.
    req = ActionRequest("s1", 1, "click", target="window",
                        params={"x": 1})
    assert req.target is TargetScope.WINDOW
    assert len(req.fingerprint()) == 64
    cap = ActionCapability("click", reversibility="reversible")
    assert cap.reversibility is Reversibility.REVERSIBLE
    assert cap.to_dict()["reversible"] is True
    for kw in (
        dict(session_id=["s"]), dict(step_no=True), dict(step_no=0),
        dict(step_no="1"), dict(action=["click"]), dict(action=""),
        dict(action="a\nb"), dict(target="banana"), dict(target=["w"]),
        dict(target_ref=["x"]), dict(params=[("x", 1)]),
        dict(params={"x": float("nan")}), dict(params={"x": b"abc"}),
        dict(params={1: "x"}), dict(expected_focus=["f"]),
    ):
        base = dict(session_id="s1", step_no=1, action="click")
        base.update(kw)
        with pytest.raises(ValueError):
            ActionRequest(**base)
    for kw in (dict(action=["click"]), dict(action=""),
               dict(reversibility="banana"), dict(reason=["x"])):
        base = dict(action="click")
        base.update(kw)
        with pytest.raises(ValueError):
            ActionCapability(**base)
    # Params are deep-copied: mutating the caller's nested dict must
    # not rewrite the fingerprinted action after confirmation.
    params = {"nested": {"a": 1}}
    req = ActionRequest("s1", 1, "click", params=params)
    before = req.fingerprint()
    params["nested"]["a"] = 99
    assert req.params["nested"]["a"] == 1
    assert req.fingerprint() == before


def test_result_and_ticket_shapes_judged():
    from src.automation.contracts import (
        AutomationActionResult, ConfirmationTicket, TicketConsumeResult,
    )

    assert AutomationActionResult("executed", "click", ok=True).ok is True
    for kw in (dict(status="banana"), dict(status=["executed"]),
               dict(action=["click"]), dict(ok="false"), dict(ok=1),
               dict(error=["x"]), dict(detail=[("a", 1)]),
               dict(executed_at="x"), dict(executed_at=float("nan"))):
        base = dict(status="executed", action="click", ok=True)
        base.update(kw)
        with pytest.raises(ValueError):
            AutomationActionResult(**base)
    detail = {"nested": {"a": 1}}
    result = AutomationActionResult("executed", "click", ok=True, detail=detail)
    detail["nested"]["a"] = 99
    assert result.detail["nested"]["a"] == 1
    ticket = ConfirmationTicket("t1", "alice", "s1", 1, "fp", "p", 123.0)
    assert ticket.expires_at == 123.0
    for kw in (dict(ticket=["t"]), dict(principal=["a"]),
               dict(step_no=True), dict(action_fingerprint=["f"]),
               dict(preview=["p"]), dict(expires_at="x"),
               dict(expires_at=float("inf"))):
        base = dict(ticket="t1", principal="alice", session_id="s1",
                    step_no=1, action_fingerprint="fp", preview="p",
                    expires_at=123.0)
        base.update(kw)
        with pytest.raises(ValueError):
            ConfirmationTicket(**base)
    with pytest.raises(ValueError):
        TicketConsumeResult(ok="false")


def test_observation_read_surface_cleaned():
    from src.automation.contracts import (
        ElementInfo, Observation, TargetScope, WindowInfo,
    )

    window = WindowInfo(
        7, title=["x"], pid=True, foreground="false", visible=1,
        bounds="abcd", elements_supported=False, element_count=5,
    )
    data = window.to_dict()
    assert data["title"] == ""
    assert data["pid"] is None
    assert data["foreground"] is False
    assert data["visible"] is False
    assert data["bounds"] is None
    assert data["element_count"] == 0
    element = ElementInfo("x", class_name=["c"], enabled="false",
                          bounds=(1, 2, 3))
    assert element.to_dict()["handle"] == 0
    assert element.to_dict()["enabled"] is False
    assert element.to_dict()["bounds"] is None
    summary = {"nested": {"a": 1}}
    obs = Observation(
        scope="window", captured_at="x", summary=summary,
        foreground={"handle": 1}, windows=({"handle": 1}, window),
        elements=[element, {"handle": 2}], truncated="false",
    )
    assert obs.scope is TargetScope.WINDOW
    assert obs.foreground is None
    assert obs.windows == (window,)
    assert obs.elements == (element,)
    assert obs.truncated is False
    summary["nested"]["a"] = 99
    assert obs.summary["nested"]["a"] == 1
    assert len(obs.digest()) == 64
    assert Observation(scope="banana").scope is TargetScope.SCREEN


def _session(backend):
    from unittest.mock import MagicMock

    from src.automation.sessions import AutomationSession

    guard = MagicMock()
    guard.check.return_value = MagicMock(allowed=True, reason="",
                                         message="", detail={})
    guard.tripped = False
    broker = MagicMock()
    broker.consume.return_value = MagicMock(ok=True, reason="")
    estop = MagicMock()
    estop.active = False
    session = AutomationSession(
        principal="alice", principal_kind="human", backend=backend,
        guard=guard, broker=broker, audit=MagicMock(),
        estop=estop,
    )
    return session, guard


def test_session_backend_garbage_result_fails_closed():
    from unittest.mock import MagicMock

    from src.automation.contracts import (
        ActionCapability, ConfirmationTicket, Observation,
    )

    for garbage in (
        MagicMock(ok="false", observation=None, error=None, detail={}),
        MagicMock(ok=1, observation=None, error=None, detail={}),
        None,
        "executed",
    ):
        backend = MagicMock()
        backend.observe.return_value = Observation()
        backend.capability.return_value = ActionCapability("click")
        backend.execute.return_value = garbage
        session, guard = _session(backend)
        plan = session.plan(action="click", target_ref="app")
        ticket = ConfirmationTicket("t1", "alice", session.session_id,
                                    1, plan.fingerprint(), "p", 4102444800.0)  # 2100, judged max
        result = session.execute(plan, ticket)
        assert result.ok is False, garbage
        assert result.status == "failed"
        guard.record_failure.assert_called()
        guard.record_success.assert_not_called()


def test_session_backend_garbage_capability_irreversible():
    from unittest.mock import MagicMock

    backend = MagicMock()
    backend.capability.return_value = MagicMock(
        reversibility="banana", reversible=True, reason=["x"])
    session, _guard = _session(backend)
    plan = session.plan(action="click", target_ref="app")
    described = session.describe(plan)
    assert described["reversible"] is False
    assert described["reversibility"] == "irreversible"
    backend.capability.side_effect = RuntimeError("boom")
    assert session.describe(plan)["reversible"] is False


def test_desktop_action_models_judged():
    from src.ai.desktop_control.models import (
        DesktopActionResult, DesktopAuditEntry, make_record_event,
    )

    assert DesktopActionResult("wait", True, verified=True).ok is True
    for kw in (dict(kind=["wait"]), dict(kind=""), dict(kind="a\nb"),
               dict(ok="false"), dict(verified="false"),
               dict(detail=[("a", 1)]), dict(ts="x")):
        base = dict(kind="wait", ok=True)
        base.update(kw)
        with pytest.raises(ValueError):
            DesktopActionResult(**base)
    with pytest.raises(ValueError):
        DesktopAuditEntry("wait", {}, ok="false", verified=False)
    with pytest.raises(ValueError):
        make_record_event("wait", [("a", 1)])
    with pytest.raises(ValueError):
        make_record_event(["wait"], {})
    params = {"nested": {"a": 1}}
    event = make_record_event("wait", params)
    params["nested"]["a"] = 99
    assert event["params"]["nested"]["a"] == 1
