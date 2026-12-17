import asyncio, json, os, sys, threading, time
from datetime import timedelta
from pathlib import Path

STATE = Path("/tmp/hatchet-spike/state")
def mark(name, data=""):
    with open(STATE / name, "a") as f:
        f.write(f"{time.time():.1f} {data}\n")
def count(name):
    p = STATE / name
    return len(p.read_text().splitlines()) if p.exists() else 0

from hatchet_sdk import Hatchet, Context, DurableContext
hatchet = Hatchet.from_embedded()

@hatchet.task(name="spike-flaky", retries=3, backoff_factor=1.0, backoff_max=timedelta(seconds=5))
async def flaky(input, ctx: Context):
    mark("flaky.log", f"attempt={ctx.attempt_number}")
    if count("flaky.log") < 3:
        raise RuntimeError("flaky boom")
    return {"ok": True, "attempts": count("flaky.log")}

@hatchet.task(name="spike-poison", retries=2, backoff_factor=1.0, backoff_max=timedelta(seconds=5))
async def poison(input, ctx: Context):
    mark("poison.log", f"attempt={ctx.attempt_number}")
    raise RuntimeError("poison always fails")

@hatchet.task(name="spike-long", retries=0, execution_timeout=timedelta(seconds=180), max_reassignments_allowed=5)
async def long_task(input, ctx: Context):
    mark("long.log", f"start attempt={ctx.attempt_number}")
    await asyncio.sleep(60)
    mark("long.log", f"end attempt={ctx.attempt_number}")
    return {"ok": True}

@hatchet.durable_task(name="spike-approval", execution_timeout=timedelta(minutes=30))
async def approval(input, ctx: DurableContext):
    mark("approval.log", "waiting")
    res = await ctx.aio_wait_for_event("jarvis:approval", scope="spike-approval-1", lookback_window=timedelta(hours=1))
    mark("approval.log", f"got {res}")
    return {"approved": True, "payload": str(res)}

@hatchet.task(name="spike-cron", on_crons=["* * * * *"])
async def cron_task(input, ctx: Context):
    mark("cron.log", "fired")
    return {"ok": True}

def start_worker():
    w = hatchet.worker("spike-worker", workflows=[flaky, poison, long_task, approval, cron_task])
    t = threading.Thread(target=w.start, daemon=True)
    t.start()
    return w

async def phase1():
    start_worker()
    await asyncio.sleep(3)
    print("ENGINE_VERSION", await hatchet.aio_get_engine_version(), flush=True)
    r = await flaky.aio_run()
    print("FLAKY_RESULT", r, "attempts_file", count("flaky.log"), flush=True)
    try:
        r = await poison.aio_run()
        print("POISON_UNEXPECTED_OK", r, flush=True)
    except Exception as e:
        print("POISON_FAILED_AS_EXPECTED", type(e).__name__, str(e)[:200], "attempts_file", count("poison.log"), flush=True)
    ref_a = await approval.aio_run(wait_for_result=False)
    ref_l = await long_task.aio_run(wait_for_result=False)
    print("REF_APPROVAL", repr(ref_a), flush=True)
    print("REF_LONG", repr(ref_l), flush=True)
    ids = {"approval": getattr(ref_a, "workflow_run_id", None), "long": getattr(ref_l, "workflow_run_id", None)}
    (STATE / "ids.json").write_text(json.dumps(ids))
    for _ in range(60):
        if count("long.log") >= 1 and count("approval.log") >= 1:
            break
        await asyncio.sleep(1)
    print("READY_TO_KILL ids=", ids, "long_log=", (STATE/"long.log").read_text() if (STATE/"long.log").exists() else None, flush=True)
    while True:
        await asyncio.sleep(60)

async def phase2():
    ids = json.loads((STATE / "ids.json").read_text())
    start_worker()
    await asyncio.sleep(3)
    print("ENGINE_VERSION", await hatchet.aio_get_engine_version(), flush=True)
    for k, rid in ids.items():
        try:
            print("STATUS_AFTER_RESTART", k, rid, hatchet.runs.get_status(rid), flush=True)
        except Exception as e:
            print("STATUS_ERR", k, type(e).__name__, str(e)[:200], flush=True)
    ev = hatchet.events.push("jarvis:approval", {"decision": "approved", "by": "spike"}, scope="spike-approval-1")
    print("EVENT_PUSHED", repr(ev)[:200], flush=True)
    deadline = time.time() + 180
    done = {}
    while time.time() < deadline and len(done) < 2:
        for k, rid in ids.items():
            if k in done: continue
            try:
                st = str(hatchet.runs.get_status(rid))
            except Exception as e:
                st = f"ERR {e}"
            print("POLL", k, st, flush=True)
            if "COMPLETED" in st or "SUCCEEDED" in st or "FAILED" in st or "CANCELLED" in st:
                done[k] = st
        if len(done) < 2:
            await asyncio.sleep(5)
    print("FINAL", done, flush=True)
    for k, rid in ids.items():
        try:
            print("RESULT", k, hatchet.runs.get_result(rid), flush=True)
        except Exception as e:
            print("RESULT_ERR", k, type(e).__name__, str(e)[:200], flush=True)
    # cron: wait up to 90s for a fire
    c0 = count("cron.log")
    for _ in range(18):
        if count("cron.log") > c0:
            break
        await asyncio.sleep(5)
    print("CRON_FIRES_TOTAL", count("cron.log"), flush=True)
    for name in ["flaky.log","poison.log","long.log","approval.log","cron.log"]:
        p = STATE / name
        print("LOG", name, p.read_text().replace("\n"," | ") if p.exists() else "MISSING", flush=True)
    try:
        print("POISON_STATUS", hatchet.runs.get_status("66ba194d-7bca-48df-9efe-7f3adb1ce290"), flush=True)
    except Exception as e:
        print("POISON_STATUS_ERR", type(e).__name__, str(e)[:200], flush=True)
    ref2 = await long_task.aio_run(wait_for_result=False)
    (STATE / "ids2.json").write_text(json.dumps({"long2": ref2.workflow_run_id}))
    for _ in range(60):
        if count("long.log") >= 3:
            break
        await asyncio.sleep(1)
    print("READY_TO_KILL2", ref2.workflow_run_id, flush=True)
    while True:
        await asyncio.sleep(60)

async def phase3():
    ids = json.loads((STATE / "ids2.json").read_text())
    start_worker()
    await asyncio.sleep(3)
    print("ENGINE_VERSION", await hatchet.aio_get_engine_version(), flush=True)
    rid = ids["long2"]
    deadline = time.time() + 240
    st = ""
    while time.time() < deadline:
        try:
            st = str(hatchet.runs.get_status(rid))
        except Exception as e:
            st = f"ERR {e}"
        print("POLL long2", st, flush=True)
        if "COMPLETED" in st or "SUCCEEDED" in st or "FAILED" in st or "CANCELLED" in st:
            break
        await asyncio.sleep(5)
    print("FINAL long2", st, flush=True)
    try:
        print("RESULT long2", hatchet.runs.get_result(rid), flush=True)
    except Exception as e:
        print("RESULT_ERR", type(e).__name__, str(e)[:200], flush=True)
    print("CRON_FIRES_TOTAL", count("cron.log"), flush=True)
    for name in ["flaky.log","poison.log","long.log","approval.log","cron.log"]:
        p = STATE / name
        print("LOG", name, p.read_text().replace(chr(10)," | ") if p.exists() else "MISSING", flush=True)
    hatchet.stop_embedded()
    print("PHASE3_DONE", flush=True)

if __name__ == "__main__":
    asyncio.run({"phase1": phase1, "phase2": phase2, "phase3": phase3}[sys.argv[1]]())
