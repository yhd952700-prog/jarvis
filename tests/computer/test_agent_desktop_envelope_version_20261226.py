"""信封 version/矛盾面 fail-closed：合同 2.x 以外、缺失、非字符串、
ok=true 却带 error，一律坏信封，写命令绝不发出。"""
from __future__ import annotations
import json, os
import pytest
REF = "@snap1:e3"

def _backend(tmp_path, get_payload):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary = tmp_path / "agent-desktop"; binary.write_text("#!/bin/sh\necho '{}'\n"); os.chmod(binary, 0o755)
    calls = []
    class Proc:
        def __init__(s, stdout, returncode=0): s.stdout, s.returncode = stdout, returncode
    def runner(argv, input=None, timeout=None):
        calls.append(list(argv)); cmd = argv[1]
        if cmd == "get": return Proc(json.dumps(get_payload))
        if cmd == "snapshot": return Proc(json.dumps({"version":"2.7","ok":True,"command":"snapshot","data":{"ref_count":1}}))
        return Proc(json.dumps({"version":"2.7","ok":True,"command":cmd,"data":{}}))
    return AgentDesktopBackend(binary=str(binary), space_id="s", employee_id="e", runner=runner, estop_active=lambda: False), calls

def _req():
    from src.automation.contracts import ActionRequest
    return ActionRequest(session_id="s", step_no=1, action="click_ref", params={"ref": REF})

GOOD = {"version":"2.7","ok":True,"command":"get","data":{"property":"text","ref":REF,"value":"OK"}}

@pytest.mark.parametrize("mut", [
    lambda p: p.pop("version"),
    lambda p: p.update(version="3.0"),
    lambda p: p.update(version="1.9"),
    lambda p: p.update(version=2.7),
    lambda p: p.update(version=""),
    lambda p: p.update(error={"code":"STALE_REF"}),
])
def test_bad_version_or_contradiction_blocks_write(tmp_path, mut):
    payload = json.loads(json.dumps(GOOD)); mut(payload)
    backend, calls = _backend(tmp_path, payload)
    result = backend.execute(_req())
    assert not result.ok
    assert not any(c[1] == "click" for c in calls)

def test_contract_2x_minor_accepted(tmp_path):
    payload = json.loads(json.dumps(GOOD)); payload["version"] = "2.9"
    backend, calls = _backend(tmp_path, payload)
    result = backend.execute(_req())
    assert result.ok
    assert any(c[1] == "click" for c in calls)
