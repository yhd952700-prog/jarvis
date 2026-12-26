"""写 CLI 发出前紧邻复核急停：verify 后急停触发，写命令绝不发出。"""
from __future__ import annotations
import json, os
REF = "@snap1:e3"

def _backend(tmp_path, estop):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary = tmp_path / "agent-desktop"; binary.write_text("#!/bin/sh\n"); os.chmod(binary, 0o755)
    calls = []
    class Proc:
        def __init__(self, stdout): self.stdout, self.returncode = stdout, 0
    def runner(argv, input=None, timeout=None):
        calls.append(argv[1])
        cmd = argv[1]
        data = ({"property": "text", "ref": argv[2], "value": "OK"} if cmd == "get"
                else {"snapshot_id": "snap1", "ref_count": 1, "tree": {}} if cmd == "snapshot"
                else {"action": cmd})
        return Proc(json.dumps({"version": "2.7", "ok": True, "command": cmd, "data": data}))
    return AgentDesktopBackend(binary=str(binary), runner=runner,
                               estop_active=lambda: estop["on"]), calls

def _req(action, **params):
    from src.automation.contracts import ActionRequest
    return ActionRequest(session_id="s", step_no=1, action=action, params=params)

def test_estop_after_verify_blocks_click(tmp_path):
    estop = {"on": False}
    backend, calls = _backend(tmp_path, estop)
    orig = backend._verify_ref
    def verify_then_stop(ref):
        orig(ref); estop["on"] = True
    backend._verify_ref = verify_then_stop
    result = backend.execute(_req("click_ref", ref=REF))
    assert not result.ok and result.error == "emergency_stopped"
    assert "click" not in calls

def test_estop_blocks_type_and_open_but_not_snapshot(tmp_path):
    estop = {"on": True}
    backend, calls = _backend(tmp_path, estop)
    assert not backend.execute(_req("type_ref", ref=REF, text="x")).ok
    assert "type" not in calls
    assert backend.observe().summary["element_count"] == 1

def test_no_estop_write_proceeds(tmp_path):
    backend, calls = _backend(tmp_path, {"on": False})
    assert backend.execute(_req("click_ref", ref=REF)).ok
    assert "click" in calls
