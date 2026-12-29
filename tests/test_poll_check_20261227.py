import asyncio, json, tempfile
from pathlib import Path

GARBAGE = ["x", "100", [], {}, None, True, float("nan"), float("inf")]

def test_poll_value_judgement():
    from src.common.poll_value import (
        clean_poll_report, clean_poll_result, judged_poll_delay_ms,
        judged_poll_ms, poll_count, poll_enabled, poll_job_id,
        poll_now_or_raise)
    assert judged_poll_delay_ms(250) == 250.0
    assert judged_poll_delay_ms(-5) == 0.0
    assert judged_poll_delay_ms(10**18) == 3_600_000.0
    for v in GARBAGE:
        assert judged_poll_delay_ms(v) == 30_000.0, v
    assert judged_poll_ms(500) == 500
    assert judged_poll_ms(50) == 100
    assert judged_poll_ms(10**18) == 60_000
    for v in GARBAGE + [-5, 0]:
        assert judged_poll_ms(v) == 500, v
    assert poll_now_or_raise(123.5) == 123.5
    assert poll_now_or_raise(None) > 0
    for v in ["x", "100", [], {}, True, float("nan"), float("inf"), -1]:
        try:
            poll_now_or_raise(v); raise AssertionError(v)
        except ValueError:
            pass
    assert poll_count(3) == 3
    for v in GARBAGE + [-2, 1.5, "3"]:
        assert poll_count(v) == 0, v
    assert poll_count(10**18) == 1_000_000
    assert poll_enabled(True) is True
    for v in ["false", "true", 1, [], None]:
        assert poll_enabled(v) is False, v
    assert clean_poll_report({"polled": 2, "errors": "x"}, ("polled", "errors")) == {"polled": 2, "errors": 0}
    assert clean_poll_report("x", ("polled",)) is None
    assert poll_job_id("job-1") == "job-1"
    for v in [[], {}, None, True, float("nan"), "", " a", "a b", "x" * 300]:
        assert poll_job_id(v) is None, v
    cleaned = clean_poll_result(
        {"job_id": "j1", "status": {"secret": 1},
         "output_model": ["y"], "extra": "secret"}, "j1")
    assert cleaned == {"job_id": "j1", "status": "unknown",
                       "output_model": None}
    assert clean_poll_result("succeeded", "j1") is None
    assert clean_poll_result(
        {"status": "succeeded", "output_model": "m1"}, "j1") == {
            "job_id": "j1", "status": "succeeded", "output_model": "m1"}

def test_adaptive_scheduler_garbage_delay_and_callables():
    from src.integrations.openmausbot.adaptive_poll import AdaptiveScheduler
    class Handle:
        def cancel(self): pass
    for delay, want in [(float("nan"), 30_000.0), (float("inf"), 30_000.0),
                        ("100", 30_000.0), (True, 30_000.0),
                        ([], 30_000.0), (10**18, 3_600_000.0), (5, 5.0)]:
        got = []
        s = AdaptiveScheduler(lambda d=delay: d, lambda: None,
                              timer_factory=lambda d, cb: got.append(d) or Handle())
        s.schedule(); assert got == [want], delay
    for gd, run in [(None, lambda: None), (lambda: 1, None), ("x", "y")]:
        try:
            AdaptiveScheduler(gd, run); raise AssertionError((gd, run))
        except (TypeError, ValueError):
            pass
    s = AdaptiveScheduler(lambda: 1, lambda: None,
                          timer_factory=lambda d, cb: object())
    try:
        s.schedule(); raise AssertionError("handle")
    except (TypeError, ValueError):
        assert s.pending is False

def test_dpi_watcher_garbage_poll_ms():
    from src.desktop.dpi import DpiWatcher
    for v in GARBAGE + [-5, 0]:
        assert DpiWatcher(object(), lambda d: None, poll_ms=v)._poll_ms == 500, v
    assert DpiWatcher(object(), lambda d: None, poll_ms=10**18)._poll_ms == 60_000
    assert DpiWatcher(object(), lambda d: None, poll_ms=250)._poll_ms == 250

def test_rss_poll_due_now_and_enabled():
    from src.ai.rss_monitor import poll_due
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "rss.json"
        sub = {"id": "s1", "name": "x", "url": "https://example.com/f",
               "enabled": "false", "interval_seconds": 3600,
               "consecutive_failures": 0, "last_fetch_at": 0}
        p.write_text(json.dumps(
            {"subscriptions": [sub], "entries": [], "seen_keys": []}))
        out = poll_due(path=p, now=100000.0,
                       fetcher=lambda *a, **k: (_ for _ in ()).throw(RuntimeError()))
        assert out["polled"] == 0, out
        for v in ["x", "100", [], {}, True, float("nan"), float("inf"), -1]:
            try:
                poll_due(path=p, now=v); raise AssertionError(v)
            except ValueError:
                pass

def test_external_poll_followups_garbage_now():
    from src.ai.external_requests import poll_followups
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "ext.json"
        p.write_text(json.dumps({"requests": [], "profiles": {}}))
        for v in ["x", "100", [], {}, True, float("nan"), float("inf"), -1]:
            try:
                poll_followups(now=v, notifier=lambda *a: None, path=p)
                raise AssertionError(v)
            except ValueError:
                pass

def test_bot_patrol_poll_reports_cleaned():
    from src.ai.bot_patrol import run_patrol_once
    async def go():
        return await run_patrol_once(
            pumps={}, queue=object(), estop_fn=lambda: True,
            now=100000.0, state_path=Path(tempfile.mkdtemp()) / "s.json",
            radar_scan=lambda **k: {"fresh": -1, "opportunities": "x",
                                    "risks": True, "watches": 2,
                                    "errors": 10**18},
            rss_poll=lambda **k: {"polled": "3", "new_entries": -1,
                                  "errors": 1},
            external_poll=lambda **k: "garbage",
            contract_poll=lambda **k: {"due": 1.5, "notified": 2,
                                       "errors": None})
    out = asyncio.run(go())
    assert out["radar"] == {"fresh": 0, "opportunities": 0, "risks": 0,
                            "watches": 2, "errors": 1_000_000}, out["radar"]
    assert out["rss"] == {"polled": 0, "new_entries": 0, "errors": 1}
    assert out["external_requests"] == {"due": 0, "notified": 0, "errors": 1}
    assert out["contract_expiry"] == {"due": 0, "notified": 2, "errors": 0}

def test_distill_poll_garbage():
    from src.ai.distill_finetune import FineTuneService, StubChannel
    ch = StubChannel()
    for v in [[], {}, None, True, "", 123]:
        out = ch.poll(v)
        assert out["status"] == "unknown" and out["job_id"] is None, (v, out)
    class Bad:
        name = "bad"; is_stub = False
        def poll(self, jid):
            return {"status": {"secret": 1}, "output_model": ["y"],
                    "extra": "secret"}
    class Store:
        saved = None
        def get(self, jid):
            return {"job_id": jid, "channel": "bad", "is_stub": False,
                    "status": "submitted", "output_model": ""}
        def record(self, job):
            self.saved = dict(job); return job
    store = Store()
    out = FineTuneService(store=store).poll_job(Bad(), "j1")
    assert out == {"job_id": "j1", "status": "unknown",
                   "output_model": None}, out
    # training-check-c: an unknown poll never writes the ledger
    assert store.saved is None
    class Bad2:
        name = "bad"; is_stub = False
        def poll(self, jid): return "succeeded"
    out = FineTuneService(store=Store()).poll_job(Bad2(), "j1")
    assert out["status"] == "unknown", out
