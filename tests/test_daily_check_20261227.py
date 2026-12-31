"""daily-check guards: daily-brief/daily-run/morning-briefing
dual-engine contract residual shapes fail closed (20261227)."""
import pytest

import src.dual_engine.daily_brief_judgement as brief
import src.dual_engine.daily_run_judgement as run
import src.dual_engine.morning_briefing_judgement as morning

SECRET = "SECRET123"
CASES = [
    (brief, "assemble", brief.DailyBriefContractError,
     brief.DailyBriefRefusalError, brief.DailyBriefClient,
     "DailyBriefCoreError"),
    (run, "next_run", run.DailyRunContractError,
     run.DailyRunRefusalError, run.DailyRunClient,
     "DailyRunCoreError"),
    (morning, "briefing", morning.MorningBriefingContractError,
     morning.MorningBriefingRefusalError,
     morning.MorningBriefingClient, "MorningBriefingCoreError"),
]


@pytest.mark.parametrize("mod,method,err,refusal,client,core", CASES)
def test_envelope_and_build_judged(mod, method, err, refusal,
                                   client, core):
    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id(" space-1 ") == "space-1"
    ok = mod.build_request(method, "global_legacy",
                           {"api_key": SECRET, "count": 2})
    assert ok == {"method": method, "space_id": "global_legacy",
                  "params": {"count": 2}}
    for bad_method, space, params in [
            (["x"], "global_legacy", {}),
            (SECRET, "global_legacy", {}),
            (method, "x" * 100000, {}),
            (method, {"k": SECRET}, {}),
            (method, "global_legacy", "abc"),
            (method, "global_legacy", ["x"])]:
        with pytest.raises(Exception) as exc:
            mod.build_request(bad_method, space, params)
        assert SECRET not in str(exc.value)
        assert not isinstance(exc.value, (TypeError, ValueError))


@pytest.mark.parametrize("mod,method,err,refusal,client,core", CASES)
def test_unwrap_judged(mod, method, err, refusal, client, core):
    assert mod.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}
    for bad in (["x"], "x", None,
                {"ok": False, "error": {"name": {"k": SECRET},
                                        "message": {"k": SECRET}}}):
        with pytest.raises(err) as exc:
            mod.unwrap_response(bad)
        assert SECRET not in str(exc.value)
    with pytest.raises(refusal) as exc:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_input", "message": "nope",
            "params": {"api_key": SECRET, "field": "hour"}}})
    assert exc.value.reason == "bad_input"
    assert exc.value.params == {"field": "hour"}
    assert SECRET not in str(exc.value)


@pytest.mark.parametrize("mod,method,err,refusal,client,core", CASES)
def test_client_and_sidecar_judged(mod, method, err, refusal,
                                   client, core):
    def boom(request):
        raise RuntimeError(SECRET)
    with pytest.raises(Exception) as exc:
        client(boom).call(method, "global_legacy", {})
    assert SECRET not in str(exc.value)
    assert "RuntimeError" in str(exc.value)

    calls = []

    class Sidecar:
        def call(self, *args, **kwargs):
            calls.append((args, kwargs))
            return {"outcome": {"verdict": "ok"}}

    transport = mod.sidecar_transport(Sidecar())
    for garbage in ({"space_id": {"k": SECRET}, "method": method,
                     "params": {}},
                    {"space_id": "global_legacy", "method": ["x"],
                     "params": {}},
                    {"space_id": "global_legacy", "method": method,
                     "params": "abc"},
                    "not-a-mapping"):
        with pytest.raises(Exception) as exc:
            transport(garbage)
        assert SECRET not in str(exc.value)
    assert calls == []
    out = transport({"space_id": "global_legacy", "method": method,
                     "params": {"api_key": SECRET, "count": 1}})
    assert out == {"ok": True, "result": {"verdict": "ok"}}
    assert SECRET not in str(calls)

    class BadOutcome:
        def call(self, *args, **kwargs):
            return ["x"]

    with pytest.raises(Exception) as exc:
        mod.sidecar_transport(BadOutcome())(
            {"space_id": "global_legacy", "method": method,
             "params": {}})
    assert not isinstance(exc.value, TypeError)

    class Exploding:
        def call(self, *args, **kwargs):
            raise RuntimeError(SECRET)

    with pytest.raises(Exception) as exc:
        mod.sidecar_transport(Exploding())(
            {"space_id": "global_legacy", "method": method,
             "params": {}})
    assert SECRET not in str(exc.value)
    assert "RuntimeError" in str(exc.value)

    class Refusing:
        def call(self, *args, **kwargs):
            raise RuntimeError(f"{core}[bad_input]: nope")

    out = mod.sidecar_transport(Refusing())(
        {"space_id": "global_legacy", "method": method, "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "bad_input"
