"""observation-check 20261227 guards: residual observation surfaces."""
import json

from src.automation.contracts import Observation, TargetScope, WindowInfo
from src.automation.observe import (
    FakeWindowObserver, ObservationGate, ObservationGateDecision,
    ObservationPolicy, ObservationService, build_observation_tools,
    observation_enabled)
from src.automation.windows_observer import WindowsObserver

SECRET = "SECRETXYZ"


class FakeAudit:
    def record_observation(self, principal, observation):
        pass


class Gate:
    def evaluate(self, principal, metadata=None):
        return ObservationGateDecision(True, "ok", True, True, "human")


def _tools(observer, policy=None):
    tools = build_observation_tools(
        "human:a", policy=policy or ObservationPolicy(),
        observer=observer, gate=Gate(), audit=FakeAudit())
    return {t.name.rsplit(".", 1)[-1]: t for t in tools}


def test_admin_hard_switch_cannot_be_reenabled():
    policy = ObservationPolicy(enabled=False)
    snap = policy.enable()
    assert snap["enabled"] is False
    assert policy.enabled is False
    assert snap["disabled_reason"] == "disabled_by_config"
    # runtime disable/enable still works when configured on
    on = ObservationPolicy()
    on.disable()
    assert on.enable()["enabled"] is True


def test_env_and_policy_tamper_shapes():
    assert observation_enabled([("x", 1)]) is True

    class EvilDict(dict):
        def get(self, k, d=None):
            raise RuntimeError(SECRET)

    assert observation_enabled(EvilDict()) is True
    assert observation_enabled({ "JARVIS_AUTOMATION_OBSERVE_ENABLED": {"api_key": SECRET}}) is True
    policy = ObservationPolicy()
    policy._enabled = "false"
    policy._events = "abc"
    policy._max_per_window = "x"
    policy._window_seconds = float("inf")
    snap = policy.snapshot()
    assert snap["enabled"] is False
    assert SECRET not in json.dumps(snap)


def test_service_ctor_and_backend_shapes():
    class Obs:
        backend = {"api_key": SECRET}

        def observe(self, scope=TargetScope.WINDOW, *, include_elements=True):
            return Observation()

    svc = ObservationService(Obs(), policy=ObservationPolicy(),
                             max_windows="x", max_elements=None)
    assert SECRET not in svc.backend
    for bad in (123, None):
        try:
            ObservationService(bad, policy=ObservationPolicy())
            raise AssertionError("garbage observer accepted")
        except (TypeError, ValueError):
            pass
    try:
        ObservationService(Obs(), policy=123)
        raise AssertionError("garbage policy accepted")
    except (TypeError, ValueError):
        pass


def test_tampered_observation_rebuilt_clean():
    class TamperObs:
        backend = "fake"

        def observe(self, scope=TargetScope.WINDOW, *, include_elements=True):
            obs = Observation(windows=(WindowInfo(handle=1, title="t"),))
            object.__setattr__(obs, "windows", "abc")
            object.__setattr__(obs, "elements", None)
            object.__setattr__(obs, "summary", {"api_key": SECRET, "n": 1})
            object.__setattr__(obs, "truncated", "false")
            object.__setattr__(obs, "backend", {"api_key": SECRET})
            return obs

    svc = ObservationService(TamperObs(), policy=ObservationPolicy())
    out = svc.observe(principal="human:a")
    assert out.windows == () and out.elements == ()
    assert out.truncated is False
    assert SECRET not in json.dumps(out.to_dict())
    assert SECRET not in out.digest()


def test_tool_args_and_errors_never_echo():
    seen = {}

    class ElemObs:
        backend = "fake"

        def observe(self, scope=TargetScope.WINDOW, *, include_elements=True):
            seen["include"] = include_elements
            seen["scope"] = scope
            return Observation(summary={"ok": True})

    tools = _tools(ElemObs())
    out = json.loads(tools["capture"].fn(scope="window",
                                         include_elements="false"))
    assert out["status"] == "ok" and seen["include"] is False
    out = tools["capture"].fn(scope={"api_key": SECRET})
    assert SECRET not in out and json.loads(out)["error"] == "invalid_scope"

    class EvilStr(str):
        def __str__(self):
            raise RuntimeError(SECRET)

    out = tools["capture"].fn(scope=EvilStr("window"))
    assert SECRET not in out

    class BoomObs:
        backend = "fake"

        def observe(self, scope=TargetScope.WINDOW, *, include_elements=True):
            raise RuntimeError("boom " + SECRET)

    out = _tools(BoomObs())["capture"].fn()
    assert SECRET not in out
    out = tools["disable"].fn(reason={"api_key": SECRET})
    assert SECRET not in out


def test_decision_and_fake_scope_shapes():
    decision = ObservationGateDecision(
        allowed="false", reason={"api_key": SECRET}, enabled="false",
        principal_open=1, principal_kind={"x": SECRET})
    out = decision.as_dict()
    assert out["allowed"] is False and out["enabled"] is False
    assert out["principal_open"] is False
    assert SECRET not in json.dumps(out)
    fake = FakeWindowObserver(
        [{"handle": 1, "title": "t", "foreground": True}],
        elements={1: [{"handle": 2, "class_name": "Btn"}]})
    obs = fake.observe("garbage-scope", include_elements="false")
    assert obs.scope is TargetScope.WINDOW
    assert obs.elements == ()
    try:
        ObservationGate(policy=123).evaluate("human:a")
        raise AssertionError("garbage policy accepted")
    except (TypeError, ValueError):
        pass


def test_windows_observer_garbage_backend():
    for bad in (123, "x", object()):
        try:
            WindowsObserver(backend=bad).observe()
            raise AssertionError("garbage backend accepted")
        except Exception as exc:  # neutral AutomationError, no echo
            assert SECRET not in str(exc)

    class EvilAvail:
        @property
        def available(self):
            raise RuntimeError(SECRET)

    try:
        WindowsObserver(backend=EvilAvail()).observe()
        raise AssertionError("evil backend accepted")
    except Exception as exc:
        assert SECRET not in str(exc)
