"""agent-desktop 轻量适配负测：白名单/永禁面/session 隔离/fail-closed。"""
import json
import os
import stat

import pytest


def _fake_cli(tmp_path, payload=None, code=0):
    # 上游信封形状 {version, ok, command, data|error}（合同 2.7）；
    # payload 给定且 code!=0 时作 error.code（如 STALE_REF）。
    log = tmp_path / "argv.log"
    script = tmp_path / "agent-desktop"
    body = (
        "#!/usr/bin/env python3\n"
        "import json,sys\n"
        "argv=sys.argv[1:]\n"
        f"open({str(log)!r},'a').write(json.dumps("
        "{'argv':argv,'stdin':sys.stdin.read()})+'\\n')\n"
        f"payload={payload!r}; code={code}\n"
        "cmd=argv[0] if argv else ''\n"
        "if code:\n"
        "    err=(payload or {}).get('code','ERROR')\n"
        "    print(json.dumps({'version':'2.7','ok':False,'command':cmd,"
        "'error':{'code':err,'message':err}}))\n"
        "elif cmd=='snapshot':\n"
        "    print(json.dumps({'version':'2.7','ok':True,'command':cmd,"
        "'data':{'snapshot_id':'snap','ref_count':2,'tree':{}}}))\n"
        "elif cmd=='get':\n"
        "    print(json.dumps({'version':'2.7','ok':True,'command':cmd,"
        "'data':{'property':'text','ref':argv[1],'value':'OK'}}))\n"
        "else:\n"
        "    print(json.dumps({'version':'2.7','ok':True,'command':cmd,"
        "'data':{'action':cmd}}))\n"
        "sys.exit(code)\n")
    script.write_text(body)
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return str(script), log


def _req(action, **params):
    from src.automation.contracts import ActionRequest
    return ActionRequest(session_id="s", step_no=1, action=action, params=params)


def test_observe_counts_only_and_session_scoped(tmp_path):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary, log = _fake_cli(tmp_path)
    a = AgentDesktopBackend(binary=binary, space_id="A", employee_id="e1")
    b = AgentDesktopBackend(binary=binary, space_id="B", employee_id="e1")
    assert a.session != b.session
    obs = a.observe()
    assert obs.summary["element_count"] == 2 and obs.backend == "agent-desktop"
    calls = [json.loads(x) for x in log.read_text().splitlines()]
    assert calls[0]["argv"] == ["snapshot", "--session", a.session]


def test_forbidden_and_unsupported_never_reach_cli(tmp_path):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary, log = _fake_cli(tmp_path)
    backend = AgentDesktopBackend(binary=binary)
    for action, params in [("click_ref", {"ref": "@s:e1", "headed": True}),
                           ("type_ref", {"ref": "@s:e1", "clipboard": "x"}),
                           ("eval", {}), ("open", {"app": "cmd"})]:
        result = backend.execute(_req(action, **params))
        assert not result.ok, action
    assert not log.exists() or "headed" not in log.read_text()


def test_ref_shape_and_text_via_stdin_not_argv(tmp_path):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary, log = _fake_cli(tmp_path)
    backend = AgentDesktopBackend(binary=binary)
    assert not backend.execute(_req("click_ref", ref="@e1")).ok
    assert not backend.execute(_req("click_ref", ref="100,200")).ok
    result = backend.execute(_req("type_ref", ref="@snap:e3", text="秘密文本"))
    assert result.ok
    calls = [json.loads(x) for x in log.read_text().splitlines()]
    type_call = [c for c in calls if c["argv"][0] == "type"][0]
    assert "秘密文本" not in json.dumps(type_call["argv"])
    assert type_call["stdin"] == "秘密文本"


def test_stale_ref_failure_surfaces(tmp_path):
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary, _ = _fake_cli(tmp_path, payload={"code": "STALE_REF"}, code=1)
    backend = AgentDesktopBackend(binary=binary)
    result = backend.execute(_req("click_ref", ref="@s:e9"))
    assert not result.ok and result.error == "STALE_REF"


def test_absent_binary_fail_closed_no_fake(tmp_path, monkeypatch):
    from src.automation.contracts import AutomationError
    from src.computer.backends import (ComputerBackendUnavailable,
                                       create_computer_backend)
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    monkeypatch.delenv("JARVIS_AGENT_DESKTOP_BIN", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path))
    backend = AgentDesktopBackend()
    assert backend.available is False
    with pytest.raises(AutomationError):
        backend.observe()
    if os.name != "nt":
        with pytest.raises(ComputerBackendUnavailable):
            create_computer_backend("native")


def test_factory_prefers_agent_desktop_when_present(tmp_path, monkeypatch):
    from src.computer.backends import create_computer_backend
    from src.computer.backends.agent_desktop import AgentDesktopBackend
    binary, _ = _fake_cli(tmp_path)
    monkeypatch.setenv("JARVIS_AGENT_DESKTOP_BIN", binary)
    assert isinstance(create_computer_backend("native"), AgentDesktopBackend)
