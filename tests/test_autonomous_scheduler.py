"""10 acceptance tests for the autonomous scheduler (Hughes 2026-12-31)."""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import autonomous_scheduler as sched  # noqa: E402


def fresh(tmp_path):
    conn = sched.connect(str(tmp_path / "tasks.db"))
    sched.seed(conn)
    return conn


def test_01_completion_auto_claims_next(tmp_path):
    conn = fresh(tmp_path)
    t = sched.claim(conn, "ci", "w1")
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: tests passed")
    r = sched.review(conn, t["id"], "qg", True, "ok", next_owner="w1")
    assert r["closed"] and r["next"] and r["next"]["id"] != t["id"]
    assert r["next"]["owner"] == "w1" and r["next"]["status"] == "running"


def test_02_no_human_message_needed(tmp_path):
    # Full cycle driven only by scheduler calls (event chain).
    lines = sched.demo(str(tmp_path / "demo.db"))
    assert any("auto-claimed next" in line for line in lines)


def test_03_controller_dispatches_all_routes(tmp_path):
    conn = fresh(tmp_path)
    for route in sched.ROUTES:
        task = sched.claim(conn, route, f"owner-{route}")
        assert task is not None and task["route"] == route
        # Release the single heavy slot before dispatching the next route.
        sched.complete(conn, task["id"], f"owner-{route}", "abc1234", "evidence: route done")
        r = sched.review(conn, task["id"], "qg", True, "ok")
        # Pass auto-dispatches the route's next task; park it to free
        # the single heavy slot before dispatching the next route.
        if r["next"]:
            sched.block(conn, r["next"]["id"], f"owner-{route}",
                        "test03: park auto-dispatched next")


def test_04_agent_exit_lease_recovery(tmp_path):
    conn = fresh(tmp_path)
    t = sched.claim(conn, "database", "dead-agent", lease_seconds=1,
                    now=time.time() - 10)
    recovered = sched.recover_expired(conn)
    assert t["id"] in recovered
    again = sched.claim(conn, "database", "spare-agent")
    assert again["id"] == t["id"] and again["attempts"] >= 1


def test_05_duplicate_claim_blocked_concurrent(tmp_path):
    db = str(tmp_path / "tasks.db")
    conn = sched.connect(db)
    sched.seed(conn)
    conn.close()

    def grab(i):
        c = sched.connect(db)
        t = sched.claim(c, "sbom", f"w{i}")
        c.close()
        return t["id"] if t else None

    with ThreadPoolExecutor(max_workers=8) as pool:
        got = [x for x in pool.map(grab, range(8)) if x]
    assert len(got) == len(set(got))  # never the same task twice


def test_06_review_fail_auto_rework_and_self_review_forbidden(tmp_path):
    conn = fresh(tmp_path)
    t = sched.claim(conn, "voice", "w1")
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: tests passed")
    assert sched.review(conn, t["id"], "w1", True, "self")["ok"] is False
    r = sched.review(conn, t["id"], "qg", False, "evidence insufficient")
    assert r["rework"]
    row = conn.execute("SELECT status, attempts FROM tasks WHERE id=?",
                       (t["id"],)).fetchone()
    assert row["status"] == "pending" and row["attempts"] >= 1


def test_07_empty_queue_replenishes_from_backlog(tmp_path):
    conn = fresh(tmp_path)
    # Drain voice route queue completely.
    t = sched.claim(conn, "voice", "w1")
    for _ in range(10):
        if t is None:
            break
        sched.complete(conn, t["id"], "w1", "abc1234", "evidence: tests passed")
        # Follow the auto-dispatched chain, no human re-dispatch.
        t = sched.review(conn, t["id"], "qg", True, "ok")["next"]
    # Replenishment fires during the drain itself: the TTS backlog task
    # must have been promoted and claimed without any human action.
    titles = [r[0] for r in conn.execute(
        "SELECT title FROM tasks WHERE route='voice' AND status='done'")]
    assert any("TTS" in t for t in titles)


def test_08_resource_throttle_one_heavy_local(tmp_path):
    conn = fresh(tmp_path)
    first = sched.claim(conn, "ci", "w1")          # heavy
    assert first["resource"] == "heavy"
    second = sched.claim(conn, "vector", "w2")     # heavy queue throttled
    assert second is None or second["resource"] == "light"
    events = [e["kind"] for e in sched.activity(conn)]
    assert "throttled" in events


def test_09_six_routes_monitorable(tmp_path):
    conn = fresh(tmp_path)
    st = sched.status(conn)
    assert set(st) == set(sched.ROUTES)
    assert all(sum(v.values()) >= 2 for v in st.values())


def test_10_restart_recovers_unfinished(tmp_path):
    db = str(tmp_path / "tasks.db")
    conn = sched.connect(db)
    sched.seed(conn)
    t = sched.claim(conn, "reliability", "w1", lease_seconds=1,
                    now=time.time() - 10)
    conn.close()  # scheduler restart
    conn2 = sched.connect(db)
    recovered = sched.recover_expired(conn2)
    assert t["id"] in recovered
    assert sched.claim(conn2, "reliability", "w2")["id"] == t["id"]


def test_11_deterministic_ids_across_processes(tmp_path):
    import os
    import subprocess
    code = ("import sys; sys.path.insert(0, 'scripts');"
            "import autonomous_scheduler as s;"
            "print(s.task_id('ci', 'CI 26 unique FAILED terminal adjudication'))")
    outs = set()
    for seed in ("0", "1", "42"):
        env = dict(os.environ, PYTHONHASHSEED=seed)
        outs.add(subprocess.check_output(
            [sys.executable, "-c", code], env=env, text=True).strip())
    assert len(outs) == 1  # hashlib, not salted hash()
    # Re-seeding a DB carrying old salted-hash IDs must not duplicate.
    conn = fresh(tmp_path)
    before = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    assert sched.seed(conn) == 0
    assert conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == before


def test_12_complete_rejects_placeholder_evidence(tmp_path):
    conn = fresh(tmp_path)
    t = sched.claim(conn, "sbom", "w1")
    assert sched.complete(conn, t["id"], "w1", "not-a-sha",
                          "evidence: tests passed") is False
    assert sched.complete(conn, t["id"], "w1", "abc1234", "ok") is False
    assert sched.complete(conn, t["id"], "w1", "abc1234", "") is False
    row = conn.execute("SELECT status FROM tasks WHERE id=?",
                       (t["id"],)).fetchone()
    assert row["status"] == "running"  # honest resubmit still possible
    assert sched.complete(conn, t["id"], "w1", "abc1234",
                          "evidence: 9 passed") is True


def test_13_review_pass_auto_dispatches_without_next_owner(tmp_path):
    conn = fresh(tmp_path)
    t = sched.claim(conn, "database", "w1")
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: drill ok")
    r = sched.review(conn, t["id"], "qg", True, "verified")  # no next_owner
    assert r["closed"]
    assert r["next"] is not None
    assert r["next"]["owner"] == "w1"
    assert r["next"]["status"] == "running"


def test_14_concurrent_review_closes_once(tmp_path):
    db = str(tmp_path / "tasks.db")
    conn = sched.connect(db)
    sched.seed(conn)
    t = sched.claim(conn, "sbom", "w1")
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: sbom rows")
    conn.close()

    def verdict(i):
        c = sched.connect(db)
        r = sched.review(c, t["id"], f"qg-{i}", True, "verified")
        c.close()
        return r

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(verdict, range(4)))
    assert sum(1 for r in results if r.get("closed")) == 1
    assert sum(1 for r in results if r.get("next")) == 1


def test_15_demo_isolated_from_live_queue(tmp_path):
    live = str(tmp_path / "live.db")
    conn = sched.connect(live)
    sched.seed(conn)
    before = conn.execute(
        "SELECT status, COUNT(*) FROM tasks GROUP BY status").fetchall()
    conn.close()
    lines = sched.demo(live)  # must never open/mutate the live DB
    assert any("auto-claimed next" in line for line in lines)
    conn = sched.connect(live)
    after = conn.execute(
        "SELECT status, COUNT(*) FROM tasks GROUP BY status").fetchall()
    assert [tuple(r) for r in before] == [tuple(r) for r in after]


def test_16_route_five_states_honest(tmp_path):
    conn = fresh(tmp_path)
    states = sched.route_states(conn)
    assert set(states) == set(sched.ROUTES)
    assert all(v["state"] in sched.ROUTE_STATES for v in states.values())
    # Nothing claimed yet: no route may claim to be executing.
    assert all(v["state"] != "executing" for v in states.values())
    t = sched.claim(conn, "ci", "w1")
    assert sched.route_states(conn)["ci"]["state"] == "executing"
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: ci done")
    assert sched.route_states(conn)["ci"]["state"] == "awaiting_review"


def test_17_buffer_current_next_upcoming_prepared(tmp_path):
    conn = fresh(tmp_path)
    buf = sched.buffer(conn, "database")
    assert buf["next"] is not None  # next prepared before any delivery
    t = sched.claim(conn, "database", "w1")
    buf = sched.buffer(conn, "database")
    assert buf["current"]["id"] == t["id"]
    assert buf["next"] is not None and buf["next"]["id"] != t["id"]


def test_18_dynamic_concurrency_three_priority(tmp_path):
    conn = fresh(tmp_path)
    claimed = []
    for i in range(5):
        route, task = sched.dispatch_next(conn, f"w{i}")
        if task:
            claimed.append(route)
    assert claimed == ["ci", "sbom", "database"]  # cap 3, priority order
    states = sched.route_states(conn)
    assert states["reliability"]["state"] == "resource_waiting"
    # Freeing a slot lets the next priority route claim immediately.
    t = conn.execute("SELECT id, owner FROM tasks WHERE route='ci' "
                     "AND status='running'").fetchone()
    sched.complete(conn, t["id"], t["owner"], "abc1234", "evidence: freed")
    sched.review(conn, t["id"], "qg", True, "ok", next_owner="parked")
    # review auto-claimed ci next; park it, then dispatch fills by priority
    nxt = conn.execute("SELECT id, owner FROM tasks WHERE route='ci' "
                       "AND status='running'").fetchone()
    if nxt:
        sched.block(conn, nxt["id"], nxt["owner"], "test18 park")
    route, task = sched.dispatch_next(conn, "w-next")
    assert task is not None and route == "ci"  # highest priority refills first


def test_19_delivery_replenishes_before_review(tmp_path):
    conn = fresh(tmp_path)
    # Drain sbom to one pending, deliver running, buffer must refill.
    t = sched.claim(conn, "sbom", "w1")
    sched.complete(conn, t["id"], "w1", "abc1234", "evidence: sbom done")
    buf = sched.buffer(conn, "sbom")
    assert buf["next"] is not None  # prepared while awaiting QG
    r = sched.review(conn, t["id"], "qg", True, "ok")
    assert r["next"] is not None and r["next"]["status"] == "running"


def test_20_qg_audit_flags_unreplenished(tmp_path):
    conn = fresh(tmp_path)
    assert sched.audit(conn) == []
    # Age a ready task beyond threshold while slots are free.
    buf = sched.buffer(conn, "sbom")
    conn.execute("UPDATE tasks SET updated_at=? WHERE id=?",
                 (time.time() - 7200, buf["next"]["id"]))
    kinds = {(f["route"], f["kind"]) for f in sched.audit(conn)}
    assert ("sbom", "unclaimed_ready") in kinds


def test_20_actions_heavy_not_blocked_by_local_heavy_slot(tmp_path):
    """Priority inversion regression (2027-01-01): a lower-priority
    heavy task occupying the single local heavy slot starved CI
    (highest priority) even at 2/3 concurrency. Heavy work executed
    on GitHub Actions must not consume the local heavy slot; the
    3-route cap still applies."""
    conn = fresh(tmp_path)
    first = sched.claim(conn, "sbom", "w-sbom")  # may be light/heavy
    # Force the local heavy slot occupied by a running heavy task.
    conn.execute("UPDATE tasks SET resource='heavy' WHERE id=?",
                 (first["id"],))
    conn.commit()
    # Local dispatch: CI heavy is throttled by the occupied slot.
    route, task = sched.dispatch_next(conn, "w-local")
    assert route != "ci" or task is None or task["resource"] != "heavy"
    if task:
        sched.block(conn, task["id"], "w-local", "test20 park")
    # Actions dispatch: CI (highest priority) claims immediately.
    route, task = sched.dispatch_next(conn, "w-ci", execution="actions")
    assert route == "ci" and task is not None
    assert task["resource"] == "heavy" and task["status"] == "running"
    states = sched.route_states(conn, execution="actions")
    assert states["ci"]["state"] == "executing"
