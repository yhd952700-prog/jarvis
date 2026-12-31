"""dual-check guards: runtime/host_callback residual shapes fail-closed."""
import pytest

from src.dual_engine.host_callback import HostCallbackDispatcher
from src.dual_engine.runtime import RuntimeContractError, validate_runtime_job

SECRET = "sk-dual-secret-value"


def _job(payload=None, **kw):
    job = {"space_id": "s1", "op": "agent.step", "payload": payload or {}}
    job.update(kw)
    return job


def _reason(job, envelope="s1"):
    with pytest.raises(RuntimeContractError) as caught:
        validate_runtime_job(job, envelope_space_id=envelope)
    assert SECRET not in str(caught.value)
    assert len(str(caught.value)) < 300
    return caught.value.reason


def test_runtime_identity_shapes():
    for bad in ("x" * 100000, " s1 ", "s1\n" + SECRET, "s\ud800", "", 123, ["s1"]):
        assert _reason(_job(space_id=bad), envelope=bad) == "space_missing"
    assert _reason(_job(), envelope="x" * 100000) == "space_mismatch"
    ok = validate_runtime_job(_job(), envelope_space_id="s1")
    assert ok["space_id"] == "s1"


def test_runtime_op_and_category_no_echo():
    assert _reason(_job(op=SECRET)) == "op_unknown"
    assert _reason(_job(op="z" * 100000)) == "op_missing"
    assert _reason(_job(op=["agent.step"])) == "op_missing"
    payload = {"category": "payment", "approval_id": "a" * 100000,
                "bot_id": "b1", "approver_id": "owner"}
    assert _reason(_job(payload)) == "approval_required"
    payload["approval_id"] = "ap1"
    payload["approver_id"] = " b1 "
    assert _reason(_job(payload)) == "self_approve_forbidden"


def test_runtime_payload_key_and_size_shapes():
    class Evil:
        def __hash__(self):
            return 1

        def __str__(self):
            raise RuntimeError(SECRET)

    assert _reason(_job({Evil(): 1})) == "payload_invalid"
    assert _reason(_job({b"api_key": SECRET})) == "payload_invalid"
    assert _reason(_job({123: "v"})) == "payload_invalid"
    assert _reason(_job({"note": "y" * 2_000_000})) == "payload_too_large"
    assert _reason(_job({"run": {"bot_id": {"x": SECRET}},
                         "bot_id": {"x": SECRET}})) == "payload_invalid"


def test_runtime_error_shape_judged():
    err = RuntimeContractError(["x"], {"secret": SECRET}, status="403")
    assert SECRET not in str(err)
    assert isinstance(err.reason, str) and err.reason
    assert isinstance(err.status, int) and not isinstance(err.status, bool)


def _dispatcher(**kw):
    kw.setdefault("space_id", "s1")
    kw.setdefault("employee_id", "e1")
    kw.setdefault("handlers", {"approval.check": lambda req: {"ok": 1}})
    kw.setdefault("budget_checker", lambda req: True)
    return HostCallbackDispatcher(**kw)


def _frame(**kw):
    frame = {"type": "host.request", "id": "f1", "kind": "approval.check",
             "space_id": "s1", "employee_id": "e1", "payload": {}}
    frame.update(kw)
    return frame


def test_host_handle_never_crashes_on_garbage_kind_or_id():
    dispatcher = _dispatcher()
    for index, frame in enumerate((
            _frame(id="a", kind=["approval.check"]),
            _frame(id="b", kind={"k": SECRET}),
            _frame(id="c\n" + SECRET),
            _frame(id="d\ud800"),
            _frame(id="e", payload={b"api_key": SECRET}),
    )):
        result = dispatcher.handle(frame)
        assert result["ok"] is False, index
        assert SECRET not in str(result)


def test_host_constructor_shapes():
    for kw in ({"space_id": "s\n1"}, {"space_id": "s\ud800"},
               {"employee_id": "e" * 100000}, {"handlers": [1]},
               {"handlers": {"approval.check": "not-callable"}}):
        with pytest.raises(RuntimeContractError):
            _dispatcher(**kw)
    assert _dispatcher().handle(_frame())["ok"] is True
