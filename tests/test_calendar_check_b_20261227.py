"""calendar-check-b：双引擎 calendar.store 适配层判定守卫。

envelope/build/unwrap/client/sidecar/judge 残留面：容器 space
repr（含 secret）进 IPC、十万字 space 照收、unhashable method
崩、未知 method 回吐、裸串 params 崩、secret params 骑行、
非映射 response/error 崩、容器 error repr 回吐、transport/
sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射 outcome
崩。判定扩唯一权威 calendar_value（委托 failure_value）。
"""
from __future__ import annotations

import pytest

import src.dual_engine.calendar_store_judgement as m
from src.dual_engine.computer import (
    MissingSpaceError,
    SidecarUnavailableError,
)

S = "SECRETXYZ"


def test_envelope_judged():
    assert m.envelope_space_id({"api_key": S}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" acct1 ") == "acct1"
    assert m.envelope_space_id(None) == "global_legacy"
    assert m.envelope_space_id("") == "global_legacy"


def test_build_judged():
    with pytest.raises(m.CalendarStoreContractError) as exc:
        m.build_request(["add"], "acct1", {})
    assert S not in str(exc.value)
    with pytest.raises(m.CalendarStoreContractError) as exc:
        m.build_request("nope-" + S, "acct1", {})
    assert S not in str(exc.value)
    with pytest.raises(m.CalendarStoreContractError):
        m.build_request("add", "acct1", "phase")
    req = m.build_request(
        "add", "acct1", {"api_key": S, "phase": "validate"})
    assert req["params"] == {"phase": "validate"}
    with pytest.raises(MissingSpaceError):
        m.build_request("add", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        m.build_request("add", {"api_key": S}, {})
    # 真 typed facts 保活
    req = m.build_request(
        "list", "acct1",
        {"phase": "account_set", "filtered": True,
         "account_count": 2})
    assert req["space_id"] == "acct1"
    assert req["params"]["account_count"] == 2


def test_unwrap_judged():
    with pytest.raises(m.CalendarStoreContractError):
        m.unwrap_response("junk")
    with pytest.raises(m.CalendarStoreContractError) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": S}, "message": [S]}})
    assert S not in str(exc.value)
    with pytest.raises(m.CalendarStoreContractError):
        m.unwrap_response({"ok": False, "error": "junk"})
    with pytest.raises(m.CalendarStoreRefusalError) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": "CalendarStoreCoreError",
            "reason": "space_mismatch", "message": "mismatch",
            "params": {"api_key": S, "phase": "validate"}}})
    assert exc.value.reason == "space_mismatch"
    assert S not in str(exc.value.params)
    assert m.unwrap_response(
        {"ok": True, "result": {"action": "ok"}}) == {"action": "ok"}


def test_client_transport_no_echo():
    def boom(req):
        raise RuntimeError("down " + S)

    with pytest.raises(SidecarUnavailableError) as exc:
        m.CalendarStoreClient(boom).call("add", "acct1", {})
    assert S not in str(exc.value)


def test_sidecar_judged_zero_touch():
    calls = []

    class Fake:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"action": "ok"}}

    transport = m.sidecar_transport(Fake())
    with pytest.raises(SidecarUnavailableError):
        transport({"method": "add",
                   "space_id": {"api_key": S},
                   "params": {"api_key": S}})
    with pytest.raises(SidecarUnavailableError):
        transport("junk")
    assert calls == []
    out = transport({"method": "add", "space_id": "acct1",
                     "params": {"api_key": S, "phase": "validate"}})
    assert out == {"ok": True, "result": {"action": "ok"}}
    assert S not in str(calls)


def test_sidecar_outcome_and_exception():
    class FakeBad:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(SidecarUnavailableError):
        m.sidecar_transport(FakeBad())(
            {"method": "add", "space_id": "acct1", "params": {}})

    class FakeBoom:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)

    with pytest.raises(SidecarUnavailableError) as exc:
        m.sidecar_transport(FakeBoom())(
            {"method": "add", "space_id": "acct1", "params": {}})
    assert S not in str(exc.value)

    class FakeRefusal:
        def call(self, *a, **k):
            raise RuntimeError(
                "CalendarStoreCoreError[space_mismatch]: mismatch")

    out = m.sidecar_transport(FakeRefusal())(
        {"method": "add", "space_id": "acct1", "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "space_mismatch"
