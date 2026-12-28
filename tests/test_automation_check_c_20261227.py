"""automation-check-c guards: gateway automation consumption faces
must fail closed on tampered verdicts/outcomes/approvals."""
import time

import pytest
from fastapi import HTTPException

from src.computer.terminal.gate import ShellDecision
from src.gateway import automation as gw

SECRET = "sk-FAKESECRET1234567890"


def test_shell_decision_tamper_fail_closed():
    d = ShellDecision(allowed="false", deferred="false",
                      reason={"api_key": SECRET}, dangerous=[SECRET],
                      risk=SECRET, space_id={"x": SECRET})
    out = d.as_dict()
    assert out["allowed"] is False and out["deferred"] is False
    assert SECRET not in str(out)
    both = ShellDecision(allowed=True, deferred=True, reason="ok")
    assert both.allowed is False and both.deferred is True


def test_shell_request_and_space_resolution(monkeypatch):
    with pytest.raises(Exception):
        gw.ShellRequest(command="echo", use_shell="yes")
    with pytest.raises(Exception):
        gw.ShellRequest(command="echo", use_shell=1)
    import src.company_space as cs
    class Store:
        def list_spaces(self, p):
            return [{"space_id": {"api_key": SECRET}}, "junk",
                    {"space_id": "s1"}, {"space_id": "s1"}]
    monkeypatch.setattr(cs, "get_company_space_store", lambda: Store())
    assert gw._resolve_shell_space("owner", str({"api_key": SECRET})) == ""
    assert gw._resolve_shell_space("owner", "") == "s1"
    assert gw._resolve_shell_space("owner", "s1") == "s1"
    assert gw._resolve_shell_space("owner", "foreign") == ""


def test_run_shell_outcome_shapes(monkeypatch):
    import src.gateway.a2b as a2b
    import src.security.authority_audit as aa
    monkeypatch.setattr(aa, "record_host_command", lambda **k: None)
    cases = [
        ({"ok": "false", "message": {"api_key": SECRET}}, None),
        ({"ok": True, "result": {"stdout": {"api_key": SECRET},
                                  "stderr": [SECRET], "returncode": True}}, None),
        ({"ok": True, "result": "x"}, None),
        ({"result": {}}, None),
        ("junk", None),
        ({"ok": True, "result": {"stdout": "o", "stderr": "",
                                  "returncode": 7}}, 7),
    ]
    for outcome, code in cases:
        monkeypatch.setattr(a2b, "run_reliable_operation",
                            lambda *a, _o=outcome, **k: _o)
        out = gw._run_shell_command("echo hi", use_shell=False,
                                    dangerous=False, space_id="s1")
        assert SECRET not in str(out)
        assert out["returncode"] == code
        assert type(out["stdout"]) is str and type(out["stderr"]) is str


def test_status_and_estop_tamper(monkeypatch):
    class Reg:
        registered = "false"; combo = {"api_key": SECRET}; reason = [SECRET]
    class Estop:
        active = "false"; registration = Reg()
        def trigger(self, reason):
            return {"active": "false", "reason": {"api_key": SECRET}}
    monkeypatch.setattr(gw, "get_emergency_stop", lambda: Estop())
    monkeypatch.setattr(gw, "_gate_decision", lambda p, s="": {"allowed": False})
    monkeypatch.setattr(gw, "describe_shell",
                        lambda: {"enabled": "false", "x": {"api_key": SECRET}})
    out = gw.automation_status("", principal="owner")
    assert out["emergency_stop"]["active"] is False
    assert out["emergency_stop"]["registration"]["registered"] is False
    assert out["shell"]["enabled"] is False
    assert SECRET not in str(out)
    out2 = gw.automation_estop(gw.EstopRequest(reason=SECRET), principal="owner")
    assert out2["emergency_stop"]["active"] is False
    assert SECRET not in str(out2)


def test_shell_endpoint_decision_and_created(monkeypatch):
    monkeypatch.setattr(gw, "_resolve_shell_space", lambda p, e="": "s1")
    monkeypatch.setattr(gw, "_is_owner", lambda p: True)
    ran = []
    monkeypatch.setattr(gw, "_run_shell_command",
                        lambda c, **k: ran.append(c) or {"stdout": "", "stderr": "",
                                                         "returncode": 0, "duration_ms": 1})
    # allowed="false" must never execute
    monkeypatch.setattr(gw, "evaluate_shell", lambda c, is_owner, space_id:
                        ShellDecision(allowed="false", deferred=False, reason="ok"))
    with pytest.raises(HTTPException):
        gw.automation_shell(gw.ShellRequest(command="echo hi"), principal="owner")
    assert ran == []
    # deferred with garbage created ids / dangerous ride
    monkeypatch.setattr(gw, "evaluate_shell", lambda c, is_owner, space_id:
                        ShellDecision(allowed=False, deferred=True,
                                      reason="dangerous_requires_approval",
                                      dangerous={"api_key": SECRET},
                                      risk={"x": SECRET}, space_id="s1"))
    import src.gateway.decision_approval as da
    monkeypatch.setattr(da, "create_decision_approval",
                        lambda **k: {"approval_id": {"api_key": SECRET},
                                     "run_id": [SECRET]})
    with pytest.raises(HTTPException) as ei:
        gw.automation_shell(gw.ShellRequest(command="rm x"), principal="owner")
    assert SECRET not in str(ei.value.detail)
    assert ran == []


def test_approved_execute_binding(monkeypatch):
    import src.gateway.decision_approval as da
    import src.workflow.store as ws
    monkeypatch.setattr(gw, "_is_owner", lambda p: True)
    monkeypatch.setattr(gw, "is_shell_enabled", lambda: True)
    monkeypatch.setattr(gw, "_resolve_shell_space",
                        lambda p, e="": e if e == "s1" else "")
    ran = []
    monkeypatch.setattr(gw, "_run_shell_command",
                        lambda c, **k: ran.append(c) or {"stdout": "", "stderr": "",
                                                         "returncode": 0, "duration_ms": 1})
    base = {"status": "approved", "operation": "shell.dangerous",
            "def_id": da.SHELL_DEF_ID, "owner_account_id": "owner",
            "submitted_by": "owner", "decided_at": time.time(), "run_id": "r1"}
    class Store:
        inputs = {"command": "echo hi", "space_id": "s1"}
        def get_run(self, rid): return {"inputs": self.inputs}
        def consume_approval(self, *a, **k): return True
    store = Store()
    monkeypatch.setattr(ws, "get_workflow_store", lambda: store)
    # future decided / foreign space / overlong command / garbage approval
    for approval, inputs in [
        ({**base, "decided_at": time.time() + 10**9}, {"command": "echo hi", "space_id": "s1"}),
        (base, {"command": "echo hi", "space_id": "foreign"}),
        (base, {"command": "echo " + "x" * 5000, "space_id": "s1"}),
        ("junk", {"command": "echo hi", "space_id": "s1"}),
        ({**base, "status": {"api_key": SECRET}}, {"command": "echo hi", "space_id": "s1"}),
    ]:
        store.inputs = inputs
        monkeypatch.setattr(da, "decision_status", lambda aid, _a=approval: _a)
        with pytest.raises(HTTPException) as ei:
            gw.automation_shell_execute_approved("a1", principal="owner")
        assert SECRET not in str(ei.value.detail)
    assert ran == []
    # approval_id echo bounded
    monkeypatch.setattr(da, "decision_status", lambda aid: None)
    with pytest.raises(HTTPException) as ei:
        gw.automation_shell_execute_approved(SECRET + "x" * 5000, principal="owner")
    assert SECRET not in str(ei.value.detail)
    assert len(str(ei.value.detail)) < 500
    # legit still executes once
    store.inputs = {"command": "echo hi", "space_id": "s1"}
    monkeypatch.setattr(da, "decision_status", lambda aid: dict(base))
    out = gw.automation_shell_execute_approved("a1", principal="owner")
    assert out["status"] == "executed" and ran == ["echo hi"]
