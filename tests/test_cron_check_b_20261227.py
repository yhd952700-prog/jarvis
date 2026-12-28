"""cron-check-b 2026-12-27: dual-engine routines.schedule contract.

Residual surface after cron-check (cron_value/write/tick) and
routine/scheduler checks: the Python calling contract judged
nothing -- container space repr (secret included) rode the IPC
envelope, unhashable method / bare-string params crashed,
secret params rode, non-mapping response/error crashed while
container error repr echoed, transport exceptions echoed raw,
sidecar garbage rode / non-mapping outcome crashed, and typed
facades stringified container verdicts, read bool next_ms as
1, crashed on inf, and read allowed="false" as True.
"""
from __future__ import annotations

import pytest

from src.dual_engine.computer import (
    ComputerContractError,
    MissingSpaceError,
    SidecarUnavailableError,
)
from src.dual_engine.routines import (
    GLOBAL_SPACE,
    RoutinesScheduleClient,
    RoutinesScheduleError,
    build_request,
    routine_space_id,
    sidecar_transport,
    unwrap_response,
)

SECRET = {"api_key": "SECRET123"}


def test_space_and_build_judged():
    assert routine_space_id({"space_id": SECRET}) == GLOBAL_SPACE
    assert routine_space_id("garbage") == GLOBAL_SPACE
    assert routine_space_id({"space_id": "a" * 100000}) == GLOBAL_SPACE
    assert routine_space_id({"space_id": "space-a"}) == "space-a"
    with pytest.raises(ComputerContractError) as exc:
        build_request(["format_cron"], "space-a")
    assert "SECRET" not in str(exc.value)
    with pytest.raises(ComputerContractError) as exc:
        build_request("evil SECRET123", "space-a")
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(ComputerContractError):
        build_request("format_cron", "space-a", "cron")
    req = build_request("format_cron", "space-a",
                        {"cron": "0 9 * * *", **SECRET})
    assert req["params"] == {"cron": "0 9 * * *"}
    with pytest.raises(MissingSpaceError):
        build_request("format_cron", "a" * 100000)
    with pytest.raises(MissingSpaceError):
        build_request("format_cron", "")


def test_unwrap_judged():
    with pytest.raises(ComputerContractError):
        unwrap_response("garbage")
    with pytest.raises(ComputerContractError) as exc:
        unwrap_response({"ok": False,
                         "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(ComputerContractError) as exc:
        unwrap_response({"ok": False, "error": "SECRET123"})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(RoutinesScheduleError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": "RoutinesScheduleError", "reason": "cross_space",
            "message": "cross space refused"}})
    assert exc.value.reason == "cross_space"
    assert unwrap_response({"ok": True, "result": {"text": "ok"}}) == {
        "text": "ok"}


def test_sidecar_transport_judged_zero_touch():
    calls = []

    class Sidecar:
        def call(self, *args, **kwargs):
            calls.append((args, kwargs))
            return {"outcome": {"text": "ok"}}

    transport = sidecar_transport(Sidecar())
    for garbage in (
        {"space_id": SECRET, "method": "format_cron", "params": {}},
        {"space_id": "space-a", "method": ["x"], "params": {}},
        {"space_id": "space-a", "method": "format_cron",
         "params": "cron"},
        "garbage",
    ):
        with pytest.raises(SidecarUnavailableError):
            transport(garbage)
    assert calls == []
    ok = transport({"space_id": "space-a", "method": "format_cron",
                    "params": {"cron": "0 9 * * *", **SECRET}})
    assert ok == {"ok": True, "result": {"text": "ok"}}
    assert "SECRET123" not in repr(calls)

    class GarbageOutcome:
        def call(self, *args, **kwargs):
            return "garbage"

    with pytest.raises(SidecarUnavailableError):
        sidecar_transport(GarbageOutcome())(
            {"space_id": "space-a", "method": "format_cron",
             "params": {}})

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError("SECRET123 boom")

    with pytest.raises(SidecarUnavailableError) as exc:
        sidecar_transport(Boom())(
            {"space_id": "space-a", "method": "format_cron",
             "params": {}})
    assert "SECRET123" not in str(exc.value)


def test_client_exception_no_echo():
    def boom(request):
        raise RuntimeError("SECRET123 boom")

    with pytest.raises(SidecarUnavailableError) as exc:
        RoutinesScheduleClient(boom).format_cron("space-a", "0 9 * * *")
    assert "SECRET123" not in str(exc.value)


def _client(result):
    return RoutinesScheduleClient(
        lambda request: {"ok": True, "result": result})


def test_facade_verdicts_judged():
    with pytest.raises(ComputerContractError):
        _client({"cron": SECRET}).cron_from_preset("space-a", {})
    with pytest.raises(ComputerContractError):
        _client("garbage").format_cron("space-a", "0 9 * * *")
    assert _client({"cron": "0 8 * * 1-5"}).cron_from_preset(
        "space-a", {"freq": "Weekdays"}) == "0 8 * * 1-5"
    with pytest.raises(ComputerContractError):
        _client({"mixed_one_shot": True}).classify_schedule(
            "space-a", "0 9 * * *")
    with pytest.raises(ComputerContractError):
        _client({"decision": SECRET}).missed_run(
            "space-a", next_run_ms=0, now_ms=0, interval_ms=1)
    assert _client({"decision": "skip"}).missed_run(
        "space-a", next_run_ms=0, now_ms=0, interval_ms=1) == "skip"
    with pytest.raises(ComputerContractError):
        _client("garbage").execution_window(
            "space-a", window_start="09:00", window_end="18:00",
            timezone_name="UTC", moment_ms=0)


def test_facade_next_and_condition_fail_closed():
    for bad in (True, float("inf"), "123", {"x": 1}, -5):
        with pytest.raises((ComputerContractError,
                            SidecarUnavailableError)):
            _client({"next_ms": bad, "uneven": True}).next_uneven_run_ms(
                "space-a", "*/45 * * * *", 0, 0, "UTC")
    assert _client({"next_ms": None, "uneven": False}).next_uneven_run_ms(
        "space-a", "*/15 * * * *", 0, 0, "UTC") is None
    assert _client({"next_ms": 2700000, "uneven": True}).next_uneven_run_ms(
        "space-a", "*/45 * * * *", 0, 0, "UTC") == 2700000
    with pytest.raises(ComputerContractError):
        _client({"next_ms": None, "uneven": False}).next_uneven_run_ms(
            "space-a", "*/45 * * * *", "garbage", 0, "UTC")
    assert _client({"allowed": "false"}).condition_allows(
        "space-a", condition="weekday", timezone_name="UTC",
        moment_ms=0) is False
    assert _client({"allowed": True}).condition_allows(
        "space-a", condition="weekday", timezone_name="UTC",
        moment_ms=0) is True
