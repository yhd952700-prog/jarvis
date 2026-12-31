"""电脑控制残留 B②：agent-desktop ref 写动作前 get 复核的形状语义。

上游契约（docs/json-output + commands/observation，合同 2.7）：
每命令打印一个 JSON 信封 {version, ok, command, data|error}；
get 成功 data={property, ref, value}（value 可为 null），失败
ok=false + error.code 且退出码 1/2；snapshot data 带 ref_count/tree，
不在顶层。形状不符（非信封、ok 非 true、command 不符、data.ref
与所查 ref 不符、缺 value 键）一律 fail-closed：写命令绝不发出。
本机无 Windows 真二进制，以上游文档形状做探针。
"""
from __future__ import annotations

import json
import os

import pytest

REF = "@snap1:e3"


def _backend(tmp_path, responder):
    from src.computer.backends.agent_desktop import AgentDesktopBackend

    binary = tmp_path / "agent-desktop"
    binary.write_text("#!/bin/sh\necho '{}'\n")
    os.chmod(binary, 0o755)
    calls = []

    class Proc:
        def __init__(self, stdout, returncode=0):
            self.stdout, self.returncode = stdout, returncode

    def runner(argv, input=None, timeout=None):
        calls.append(list(argv))
        stdout, code = responder(argv[1], argv)
        return Proc(stdout, code)

    backend = AgentDesktopBackend(binary=str(binary), space_id="s1",
                                  employee_id="e1", runner=runner)
    return backend, calls


def _envelope(command, data):
    return json.dumps({"version": "2.7", "ok": True,
                       "command": command, "data": data})


def _good(command, argv):
    if command == "get":
        return _envelope("get", {"property": "text", "ref": argv[2],
                                 "value": "OK"}), 0
    if command == "snapshot":
        return _envelope("snapshot", {"snapshot_id": "snap1",
                                      "ref_count": 2, "tree": {}}), 0
    return _envelope(command, {"action": command,
                               "disposition": {"delivery": "delivered_unverified",
                                               "retry": "unsafe"}}), 0


def _req(action, **params):
    from src.automation.contracts import ActionRequest
    return ActionRequest(session_id="s", step_no=1, action=action,
                         params=params)


@pytest.mark.parametrize("action,params,cli", [
    ("click_ref", {"ref": REF}, "click"),
    ("type_ref", {"ref": REF, "text": "x"}, "type"),
    ("select_ref", {"ref": REF}, "select"),
    ("scroll_ref", {"ref": REF, "dy": 3}, "scroll"),
    ("focus", {"ref": REF}, "focus"),
    ("close", {"ref": REF}, "close"),
])
def test_ref_write_rechecks_get_first(tmp_path, action, params, cli):
    backend, calls = _backend(tmp_path, _good)
    result = backend.execute(_req(action, **params))
    assert result.ok, result.error
    verbs = [c[1] for c in calls]
    assert verbs.index("get") < verbs.index(cli), calls
    get_call = [c for c in calls if c[1] == "get"][0]
    assert get_call[2] == REF


@pytest.mark.parametrize("bad_get", [
    # ok=false 信封但退出码 0（形状/版本漂移）：不许当成功
    (json.dumps({"version": "2.7", "ok": False, "command": "get",
                 "error": {"code": "STALE_REF", "message": "gone"}}), 0),
    # 非 JSON / 空输出
    ("not json", 0),
    ("", 0),
    # 旧自创形状：顶层 elements、无信封
    (json.dumps({"elements": [{}, {}]}), 0),
    # command 不符
    (_envelope("snapshot", {"property": "text", "ref": REF,
                            "value": "OK"}), 0),
    # data.ref 指向别的元素
    (_envelope("get", {"property": "text", "ref": "@snap1:e9",
                       "value": "OK"}), 0),
    # 缺 value 键（value 可为 null，但键必须在）
    (_envelope("get", {"property": "text", "ref": REF}), 0),
    # data 非对象
    (_envelope("get", ["x"]), 0),
])
def test_get_shape_mismatch_fail_closed_no_write(tmp_path, bad_get):
    def responder(command, argv):
        if command == "get":
            return bad_get
        return _good(command, argv)

    backend, calls = _backend(tmp_path, responder)
    result = backend.execute(_req("click_ref", ref=REF))
    assert not result.ok
    assert all(c[1] != "click" for c in calls), calls


def test_get_null_value_is_valid_shape(tmp_path):
    def responder(command, argv):
        if command == "get":
            return _envelope("get", {"property": "text", "ref": REF,
                                     "value": None}), 0
        return _good(command, argv)

    backend, calls = _backend(tmp_path, responder)
    assert backend.execute(_req("click_ref", ref=REF)).ok
    assert any(c[1] == "click" for c in calls)


def test_observe_reads_ref_count_inside_data(tmp_path):
    backend, _ = _backend(tmp_path, _good)
    obs = backend.observe()
    assert obs.summary["element_count"] == 2


def test_observe_bad_envelope_fail_closed(tmp_path):
    def responder(command, argv):
        return json.dumps({"elements": [{}, {}]}), 0

    backend, _ = _backend(tmp_path, responder)
    from src.automation.contracts import AutomationError
    with pytest.raises(AutomationError):
        backend.observe()
