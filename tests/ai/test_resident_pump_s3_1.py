"""S3-1 resident pump: three stops, reroute-then-report, wake, budget, steward."""
import asyncio


from src.ai.resident_pump import ResidentPump, steward_pressure
from src.gateway.a2a import DispatchQueue
from src.gateway.task_ledger import TaskLedger


def make_pump(tmp_path, executor, **kw):
    ledger = TaskLedger(db_path=str(tmp_path / "ledger.db"))
    kw.setdefault("ledger", ledger)
    kw.setdefault("budget_check", lambda name: {})
    kw.setdefault("budget_record", lambda name, usage: None)
    # Isolate from real host pressure (CI 53307939206 shard17, E24
    # shard-05 precedent in test_s3_2_sig): the default steward reads
    # live CPU/mem via the dual-engine core; strained (or a slow cold
    # pressure call) defers claiming normal work, so wait_stopped(5)
    # expired with stop_reason None under shard load. Steward-specific
    # tests pass steward_fn explicitly and still exercise that path.
    kw.setdefault("steward_fn", lambda: {"level": "normal"})
    kw.setdefault("poll_interval", 0.02)
    kw.setdefault("approval_poll_interval", 0.01)
    return ResidentPump("bot-test", queue=DispatchQueue(), executor=executor, **kw), ledger


def test_goal_complete_stop(tmp_path):
    async def main():
        pump, ledger = make_pump(tmp_path, lambda item, route: {"status": "completed"})
        pump.submit({"id": "i1", "goal_id": "g1", "title": "one"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["state"] == "stopped"
        assert status["stop_reason"] == "goal_complete"
        assert ledger.get_task("g1")["status"] == "completed"
    asyncio.run(main())


def test_budget_stop(tmp_path):
    from src.ai.budget import BudgetExceeded

    def check(name):
        raise BudgetExceeded(name, [{"kind": "tokens", "limit": 1, "used": 1,
                                     "message": "used up"}], {})

    async def main():
        called = []
        pump, ledger = make_pump(
            tmp_path, lambda item, route: called.append(1) or {"status": "completed"},
            budget_check=check)
        pump.submit({"id": "i1", "goal_id": "g1", "title": "x"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "budget_exceeded"
        assert called == []  # blocked BEFORE execution
        assert ledger.get_task("g1")["status"] == "failed"
    asyncio.run(main())


def test_bot_monthly_cap_stop(tmp_path):
    async def main():
        pump, _ = make_pump(
            tmp_path,
            lambda item, route: {"status": "completed",
                                 "usage": {"total_tokens": 50, "calls": 1}},
            bot_monthly_token_cap=50)
        pump.submit({"id": "i1", "goal_id": "g1", "title": "a"})
        pump.submit({"id": "i2", "goal_id": "g2", "title": "b"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "budget_exceeded"
        assert status["tracked_goals"]["g1"] == "completed"
    asyncio.run(main())


def test_sovereign_suspends_then_resumes_on_approval(tmp_path):
    async def main():
        states = {"n": 0}

        def approval_status(aid):
            states["n"] += 1
            return "approved" if states["n"] >= 2 else "pending"

        seen_states = []
        pump, ledger = make_pump(
            tmp_path, lambda item, route: {"status": "completed"},
            approval_create=lambda item: "appr-1",
            approval_status=approval_status)
        orig_create = pump._approval_create

        def create(item):
            seen_states.append(pump.state)
            return orig_create(item)
        pump._approval_create = create
        pump.submit({"id": "i1", "goal_id": "g1", "title": "sovereign",
                     "sovereign": True, "sovereign_reason": "spend money"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "goal_complete"
        assert status["tracked_goals"]["g1"] == "completed"
        assert ledger.get_task("g1")["status"] == "completed"
    asyncio.run(main())


def test_sovereign_rejected_disposes_item(tmp_path):
    async def main():
        pump, ledger = make_pump(
            tmp_path, lambda item, route: {"status": "completed"},
            approval_create=lambda item: "appr-2",
            approval_status=lambda aid: "rejected")
        pump.submit({"id": "i1", "goal_id": "g1", "title": "sov", "sovereign": True})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["tracked_goals"]["g1"] == "cancelled"
        assert ledger.get_task("g1")["status"] == "cancelled"
    asyncio.run(main())


def test_reroute_after_two_same_route_failures_then_report(tmp_path):
    async def main():
        routes = []

        def boom(item, route):
            routes.append(route)
            raise RuntimeError(f"fail on {route}")

        notes = []
        pump, ledger = make_pump(tmp_path, boom,
                                 notify=lambda k, p: notes.append((k, p)))
        pump.submit({"id": "i1", "goal_id": "g1", "title": "x"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        # same route twice, then switched routes
        assert routes[0] == routes[1] == "primary"
        assert routes[2] != "primary"
        assert len(routes) >= 3
        assert notes and notes[0][0] == "stuck"
        tried = notes[0][1]["tried"]
        assert len(tried) == len(routes)
        assert {t["route"] for t in tried} >= {"primary", "alternate_path"}
        assert ledger.get_task("g1")["status"] == "failed"
        assert status["stop_reason"] == "goal_complete"
    asyncio.run(main())


def test_wake_on_new_work(tmp_path):
    async def main():
        pump, _ = make_pump(tmp_path, lambda item, route: {"status": "completed"})
        await pump.start()
        await asyncio.sleep(0.1)  # pump is suspended waiting, no work
        assert pump.state == "running"
        pump.submit({"id": "late", "goal_id": "g-late", "title": "late work"})
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "goal_complete"
        assert status["tracked_goals"]["g-late"] == "completed"
    asyncio.run(main())


def test_steward_missing_module_is_normal(monkeypatch):
    # Simulate the steward module being absent (it exists in the merged
    # tree since the RES line landed): the hook must fall back to normal
    # and never raise.
    import sys

    import src.ai

    monkeypatch.delattr(src.ai, "resource_steward", raising=False)
    monkeypatch.setitem(sys.modules, "src.ai.resource_steward", None)
    assert steward_pressure() == {"level": "normal"}


def test_steward_present_module_returns_valid_level():
    # Merged-tree integration with the RES line: the real steward module
    # is importable and the hook passes through a valid level.
    out = steward_pressure()
    assert out.get("level") in ("normal", "busy", "strained")


def test_strained_pauses_heavy_light_still_runs(tmp_path):
    async def main():
        done = []
        pump, _ = make_pump(
            tmp_path,
            lambda item, route: done.append(item["id"]) or {"status": "completed"},
            steward_fn=lambda: {"level": "strained"})
        pump.submit({"id": "h1", "goal_id": "gh", "title": "heavy", "heavy": True})
        await pump.start()
        await asyncio.sleep(0.15)
        assert done == []  # strained: nothing claimed/executed
        pump.steward_fn = lambda: {"level": "normal"}
        pump.notify_work()
        status = await pump.wait_stopped(timeout=5)
        assert done == ["h1"]
        assert status["stop_reason"] == "goal_complete"
    asyncio.run(main())


def test_gate_callback_can_block(tmp_path):
    async def main():
        done = []
        pump, _ = make_pump(
            tmp_path,
            lambda item, route: done.append(1) or {"status": "completed"},
            gate=lambda item: False, poll_interval=0.02)
        pump.submit({"id": "i1", "goal_id": "g1", "title": "x"})
        await pump.start()
        await asyncio.sleep(0.15)
        assert done == []
        await pump.stop()
    asyncio.run(main())


def test_status_surface_aggregate(tmp_path):
    from src.ai.resident_pump import get_pump_status, register_pump

    pump, _ = make_pump(tmp_path, lambda item, route: {"status": "completed"})
    register_pump(pump)
    agg = get_pump_status()
    assert "bot-test" in agg["pumps"]
    assert agg["pumps"]["bot-test"]["resident_scope"].startswith("gateway_process_only")


def test_steward_pressure_never_runs_on_event_loop_thread(tmp_path):
    # Windows L06 (run 50939345402): steward pressure reaches the
    # dual-engine supervisor, whose bounded call spawns a thread;
    # Thread.start() waits unbounded for the new thread to run, so
    # calling it on the event-loop thread froze the whole gateway
    # (watchdog stack: resident_pump.run -> steward_pressure ->
    # supervisor._call_client_bounded -> Thread.start). The pump
    # must ask for pressure off-loop.
    import threading

    seen = {}

    def steward():
        seen["ident"] = threading.get_ident()
        return {"level": "normal"}

    async def main():
        seen["loop_ident"] = threading.get_ident()
        pump, _ = make_pump(
            tmp_path,
            lambda item, route: {"status": "completed"},
            steward_fn=steward)
        pump.submit({"id": "i1", "goal_id": "g1", "title": "one"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "goal_complete"

    asyncio.run(main())
    assert seen["ident"] != seen["loop_ident"]


def test_monthly_cap_stop_isolated_from_host_pressure(tmp_path, monkeypatch):
    # Regression (CI 53307939206 shard17): even if the real host
    # steward reports strained, make_pump must not consult it, so the
    # monthly-cap stop stays deterministic under shard load.
    import src.ai.resident_pump as pump_mod

    monkeypatch.setattr(pump_mod, "steward_pressure",
                        lambda: {"level": "strained"})

    async def main():
        pump, _ = make_pump(
            tmp_path,
            lambda item, route: {"status": "completed",
                                 "usage": {"total_tokens": 50, "calls": 1}},
            bot_monthly_token_cap=50)
        assert pump.steward_fn() == {"level": "normal"}
        pump.submit({"id": "i1", "goal_id": "g1", "title": "a"})
        pump.submit({"id": "i2", "goal_id": "g2", "title": "b"})
        await pump.start()
        status = await pump.wait_stopped(timeout=5)
        assert status["stop_reason"] == "budget_exceeded"
        assert status["tracked_goals"]["g1"] == "completed"
    asyncio.run(main())
