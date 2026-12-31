"""Action-check-b guards (2026-12-27).

Registration: docs/ACTION-CHECK-B-20261227.md
Residual faces: evil-subclass hooks in action_value, tampered
contracts, AutomationError/BlockedError, unbounded Observation,
gateway automation action/observe bodies and result faces.
Prior action/automation judged faces not redone.
"""
import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="jarvis_action_check_b_")
os.environ.setdefault("AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))
os.environ.setdefault("JARVIS_AUDIT_DB_PATH", os.path.join(_TMP, "audit.db"))

import pytest  # noqa: E402

SECRET = "sk-probe-secret-12345"


class EvilStr(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilInt(int):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class EvilFloat(float):
    def __float__(self):
        return 9999999999.0


class LongStr(str):
    def __len__(self):
        return 1


def test_evil_subclass_hooks_never_judge():
    from src.automation.contracts import (
        ActionCapability, ActionRequest, AutomationActionResult,
        ConfirmationTicket, Reversibility,
    )
    from src.common.action_value import (
        enum_member_or_none, finite_time_or_none, status_or_none,
        text_or_none,
    )

    assert enum_member_or_none(EvilStr("banana"), Reversibility) is None
    assert status_or_none(EvilStr("banana")) is None
    assert finite_time_or_none(EvilFloat(1.0)) is None
    assert finite_time_or_none(10 ** 18) is None
    assert text_or_none(LongStr("x" * 5000)) is None
    with pytest.raises(ValueError):
        AutomationActionResult(status=EvilStr("banana"), action="open",
                               ok=True)
    with pytest.raises(ValueError):
        ActionRequest(session_id="s", step_no=EvilInt(5), action="open")
    with pytest.raises(ValueError):
        ActionCapability(action="open",
                         reversibility=EvilStr("reversible"))
    with pytest.raises(ValueError):
        ConfirmationTicket(ticket="t", principal="p", session_id="s",
                           step_no=1, action_fingerprint="f",
                           preview="ok", expires_at=10 ** 18)
    # Legit exact shapes still pass.
    assert ActionRequest("s", 1, "open").fingerprint()


def test_tampered_contracts_fail_closed_not_crash_or_ride():
    from src.automation.contracts import (
        ActionCapability, ActionRequest, Observation, WindowInfo,
    )

    req = ActionRequest("s", 1, "open", params={"app": "notepad"})
    object.__setattr__(req, "params", {"api_key": SECRET, "x": object()})
    with pytest.raises(ValueError):
        req.fingerprint()
    req2 = ActionRequest("s", 1, "open")
    object.__setattr__(req2, "target", {"secret": SECRET})
    with pytest.raises(ValueError):
        req2.fingerprint()
    cap = ActionCapability(action="open", reversibility="reversible")
    object.__setattr__(cap, "reversibility", EvilStr("banana"))
    assert cap.reversible is False
    assert cap.to_dict()["reversibility"] == "irreversible"
    # Unbounded observation caps and marks truncated; huge
    # bounds/pid/count clean to unknown, never ride.
    obs = Observation(windows=tuple(WindowInfo(handle=i)
                                    for i in range(5000)))
    assert len(obs.windows) <= 512
    assert obs.truncated is True
    win = WindowInfo(handle=EvilInt(3), bounds=(1, 2, 3, 10 ** 18),
                     pid=10 ** 18, element_count=10 ** 18,
                     elements_supported=True)
    assert win.handle == 0 and win.bounds is None
    assert win.pid is None and win.element_count == 0
    # Tampered window rows clean on to_dict, never crash/ride.
    object.__setattr__(win, "title", {"api_key": SECRET})
    assert SECRET not in str(win.to_dict())


def test_error_shapes_neutral_and_bounded():
    from src.ai.desktop_control.models import BlockedError, make_record_event
    from src.automation.contracts import AutomationError

    err = AutomationError({"api_key": SECRET}, "x" * 5000)
    assert err.reason == "automation_error"
    assert SECRET not in str(err) and len(str(err)) <= 2000
    assert AutomationError(EvilStr("banana")).reason == "automation_error"
    assert AutomationError("gate_closed", "closed").reason == "gate_closed"
    blocked = BlockedError({"api_key": SECRET}, "y" * 5000)
    assert SECRET not in str(blocked) and len(str(blocked)) <= 2100
    with pytest.raises(ValueError):
        make_record_event(EvilStr("mouse_click"), {})


def test_gateway_bodies_bounded_and_strict():
    from pydantic import ValidationError

    from src.gateway.automation import ActionRequestBody, ObserveRequest

    for payload in (
        {"action": "x" * 5000, "confirmed": True},
        {"action": "open", "window_title": "y" * 5000, "confirmed": True},
        {"action": "open", "space_id": "s" * 5000, "confirmed": True},
        {"action": "open", "app": "a" * 5000, "confirmed": True},
    ):
        with pytest.raises(ValidationError):
            ActionRequestBody(**payload)
    for payload in ({"space_id": "s" * 5000},
                    {"include_elements": "false"},
                    {"include_elements": 1}):
        with pytest.raises(ValidationError):
            ObserveRequest(**payload)
    assert ObserveRequest(scope="window").scope == "window"


def test_gateway_result_faces_judged():
    # Backend garbage result/capability/observation must not fake
    # success or crash after the action ran.
    from src.gateway.automation import (
        _judged_capability, _judged_observation_payload, _judged_result,
    )

    class Garbage:
        status = "banana"
        ok = "false"
        action = ["open"]
        error = {"api_key": SECRET}
        detail = {"x": object()}
        observation = {"api_key": SECRET}
        reversibility = "banana"
        reversible = "false"

    result = _judged_result(Garbage(), "open")
    assert result["ok"] is False and result["status"] == "failed"
    assert SECRET not in str(result)
    cap = _judged_capability(Garbage(), "open")
    assert cap["reversible"] is False
    assert _judged_observation_payload(Garbage()) is None
    assert _judged_observation_payload({"api_key": SECRET}) is None
