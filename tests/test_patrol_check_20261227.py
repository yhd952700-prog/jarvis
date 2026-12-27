"""patrol-check: content-patrol contract judgement (2026-12-27).

Residual dual-engine content patrol contract surface took tampered
shapes straight through: container space stringified (secret
included) into the IPC envelope, unhashable method crashed,
unknown method echoed, bare-string params crashed, secret params
rode, huge space rode, non-mapping response/error crashed while
container error repr rode, transport/sidecar exceptions echoed
raw, garbage envelope rode IPC, non-mapping outcome crashed.
Garbage fails closed; judged shapes delegate to monitor_value
(sole patrol authority) -> failure_value.
"""
from __future__ import annotations

import pytest

from src.dual_engine import content_patrol as cp

SECRET = {"api_key": "SECRET123"}


def test_envelope_garbage_reads_global():
    assert cp.envelope_space_id(SECRET) == "global_legacy"
    assert cp.envelope_space_id("x" * 100000) == "global_legacy"
    assert cp.envelope_space_id(" sp ") == "sp"
    assert cp.envelope_space_id("") == "global_legacy"


def test_build_request_judged():
    with pytest.raises(cp.ContentPatrolContractError) as e:
        cp.build_request(["judge_patrol"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(cp.ContentPatrolContractError) as e:
        cp.build_request("evil" + str(SECRET), "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(cp.ContentPatrolContractError):
        cp.build_request("judge_patrol", "global_legacy", "abc")
    req = cp.build_request("judge_patrol", "global_legacy",
                           {"threshold": 2, **SECRET})
    assert req["params"] == {"threshold": 2}
    with pytest.raises(cp.MissingSpaceError):
        cp.build_request("judge_patrol", SECRET, {})
    with pytest.raises(cp.MissingSpaceError):
        cp.build_request("judge_patrol", "x" * 100000, {})


def test_unwrap_judged():
    with pytest.raises(cp.ContentPatrolContractError):
        cp.unwrap_response("junk")
    with pytest.raises(cp.ContentPatrolContractError) as e:
        cp.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET,
            "reason": SECRET, "params": SECRET}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(cp.ContentPatrolRefusalError) as e:
        cp.unwrap_response({"ok": False, "error": {
            "name": "ContentPatrolCoreError", "message": "no",
            "reason": "bad", "params": SECRET}})
    assert e.value.params == {}
    assert cp.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_transport_no_echo():
    def bad(req):
        raise RuntimeError("boom SECRET123")
    with pytest.raises(cp.SidecarUnavailableError) as e:
        cp.ContentPatrolClient(bad).call(
            "judge_patrol", "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(cp.SidecarUnavailableError):
        cp.ContentPatrolClient(None).call(
            "judge_patrol", "global_legacy", {})


def test_sidecar_garbage_zero_touch_and_no_echo():
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": 1}

    t = cp.sidecar_transport(SC())
    with pytest.raises(cp.SidecarUnavailableError):
        t({"space_id": SECRET, "method": ["x"], "params": SECRET})
    with pytest.raises(cp.SidecarUnavailableError):
        t("junk")
    assert calls == []

    class SC2:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(cp.SidecarUnavailableError):
        cp.sidecar_transport(SC2())({
            "space_id": "global_legacy",
            "method": "judge_patrol", "params": {}})

    class SC3:
        def call(self, *a, **k):
            raise RuntimeError("down SECRET123")

    with pytest.raises(cp.SidecarUnavailableError) as e:
        cp.sidecar_transport(SC3())({
            "space_id": "global_legacy",
            "method": "judge_patrol", "params": {}})
    assert "SECRET" not in str(e.value)


def test_sidecar_typed_refusal_and_ok():
    class SC:
        def call(self, *a, **k):
            raise RuntimeError("ContentPatrolCoreError[bad]: nope")

    out = cp.sidecar_transport(SC())({
        "space_id": "global_legacy",
        "method": "judge_patrol", "params": {}})
    assert out == {"ok": False, "error": {
        "name": "ContentPatrolCoreError",
        "reason": "bad", "message": "nope"}}

    class SC2:
        def call(self, *a, **k):
            return {"outcome": {"complete": []}}

    out = cp.sidecar_transport(SC2())({
        "space_id": "global_legacy",
        "method": "judge_patrol",
        "params": {"threshold": 2, **SECRET}})
    assert out == {"ok": True, "result": {"complete": []}}


def test_judge_params_judged(monkeypatch):
    seen = {}

    class Fake:
        def call(self, method, space, params):
            seen.update(method=method, space=space, params=params)
            return {"ok": 1}

    monkeypatch.setattr(cp, "default_client", lambda: Fake())
    assert cp.judge("judge_patrol", SECRET, {"threshold": 2}) == {"ok": 1}
    assert seen["space"] == "global_legacy"
    with pytest.raises(cp.ContentPatrolContractError):
        cp.judge("judge_patrol", "global_legacy", "abc")
