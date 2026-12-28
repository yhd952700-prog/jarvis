"""binding-check-b guards: secret/unsafe riding, fake success,
usage reconciliation, descriptor hooks, stable-id probation."""
import sys
import types

from src.common.binding_value import (
    bot_key_state,
    executor_item_or_none,
    executor_out_or_none,
    gate_verdict_or_none,
    governance_block_or_none,
    reason_or_empty,
)
from src.ai.pump_binding import (
    _resolve_employee,
    bind_gateway_pump,
    build_governance_gate,
    build_orchestrator_executor,
)

SECRET = "sk-proj-" + "A" * 40


def test_secret_and_unsafe_never_ride_binding_faces():
    assert SECRET not in repr(gate_verdict_or_none(
        {"allowed": True, "reason": SECRET, "approval_id": SECRET}))
    assert bot_key_state({"bot_id": SECRET})[0] == "invalid"
    assert executor_item_or_none(
        {"description": "do " + SECRET, "bot_id": "b1"}) is None
    assert executor_item_or_none(
        {"description": "x\u202eevil"}) is None
    assert executor_item_or_none(
        {"description": "x\ud800y"}) is None
    out = executor_out_or_none(
        {"status": "completed", "result_text": SECRET,
         "goal_id": SECRET}, SECRET)
    assert SECRET not in repr(out)
    assert out["status"] == "failed"
    blocked = governance_block_or_none(
        {"allowed": False, "blocked_by": SECRET, "reason": SECRET})
    assert SECRET not in repr(blocked)
    assert reason_or_empty("a\u200bb") == ""
    assert bot_key_state({"bot_id": "a\u200bb"})[0] == "invalid"
    # Raw length first: huge padding refused, not strip-scanned in.
    assert bot_key_state({"bot_id": " " * 100000 + "b"})[0] == "invalid"
    assert executor_item_or_none(
        {"description": " " * 100000 + "x"}) is None


def test_garbage_goal_id_and_verdict_conflict_refused():
    assert executor_item_or_none(
        {"description": "x", "goal_id": {"a": SECRET}}) is None
    assert executor_item_or_none(
        {"description": "x", "goal_id": SECRET}) is None
    assert gate_verdict_or_none(
        {"allowed": True, "allow": False}) is None
    assert gate_verdict_or_none(
        {"allowed": False, "allow": False})["allow"] is False


def test_completed_garbage_result_and_usage_reconciliation():
    out = executor_out_or_none(
        {"status": "completed", "result_text": {"x": 1}}, "r")
    assert out["status"] == "failed"
    out = executor_out_or_none(
        {"status": "completed", "result_text": ""}, "r")
    assert out["status"] == "failed"
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 5,
         "aggregate": {"usage_total": {
             "tokens_in": 999, "tokens_out": 999, "calls": 999}}}, "r")
    assert out["usage"] == {"total_tokens": 0, "tokens_in": 0,
                            "tokens_out": 0, "calls": 0}
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 5,
         "aggregate": {"usage_total": {
             "tokens_in": 3, "tokens_out": 2, "calls": 1}}}, "r")
    assert out["usage"]["total_tokens"] == 5
    out = executor_out_or_none(
        {"status": "completed", "result_text": "ok",
         "tokens_used": 5,
         "aggregate": {"usage_total": {
             "tokens_in": 5, "tokens_out": 0, "calls": 0}}}, "r")
    assert out["usage"]["total_tokens"] == 0


def test_governance_default_raise_and_control_descriptor(monkeypatch):
    import src.ai.governance_control as gc

    def boom(**kwargs):
        raise RuntimeError(SECRET)

    monkeypatch.setattr(gc, "execution_blocked", boom)
    gate = build_governance_gate(lambda item: {"allow": True})
    verdict = gate({"bot_id": "b1"})
    assert verdict["allow"] is False
    assert SECRET not in repr(verdict)

    class EvilControl:
        @property
        def check_execution(self):
            raise RuntimeError(SECRET)

    try:
        build_governance_gate(lambda item: {"allow": True},
                              control=EvilControl())
        raise AssertionError("descriptor control accepted")
    except TypeError as exc:
        assert SECRET not in str(exc)


def test_executor_exception_neutral_failed(monkeypatch):
    fake = types.ModuleType("src.tasks.agent_goal")

    def boom(*args, **kwargs):
        raise RuntimeError(SECRET)

    fake.execute_agent_goal = boom
    monkeypatch.setitem(sys.modules, "src.tasks.agent_goal", fake)
    executor = build_orchestrator_executor(runner=lambda *a, **k: "ok")
    out = executor({"description": "x", "bot_id": "b1",
                    "goal_id": "g1"}, "primary")
    assert out["status"] == "failed"
    assert SECRET not in repr(out)
    assert out["goal_id"] == "g1"


def test_bind_pump_hooks_and_dict_subclass_neutral():
    class EvilPump:
        @property
        def executor(self):
            raise RuntimeError(SECRET)

        gate = None

    for pump in (EvilPump(), type("D", (dict,), {})()):
        try:
            bind_gateway_pump(pump)
            raise AssertionError("evil pump bound")
        except TypeError as exc:
            assert SECRET not in str(exc)


def test_resolve_employee_stable_id_and_vars_only(monkeypatch):
    import src.ai.employee_store as store_mod

    class Emp:
        pass

    emp = Emp()
    emp.name = "alice"
    emp.employee_id = "emp-123"
    emp.probation = {"stage": "probation"}

    class Evil:
        @property
        def name(self):
            raise RuntimeError(SECRET)

    class FakeStore:
        def load(self, name):
            return None

        def load_many(self, names):
            return [Evil(), emp]

    monkeypatch.setattr(store_mod, "EmployeeStore", FakeStore)
    assert _resolve_employee("emp-123") is emp
    assert _resolve_employee("alice") is emp
