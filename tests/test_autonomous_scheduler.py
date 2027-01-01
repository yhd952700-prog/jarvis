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
    sched.complete(conn, t["id"], "w1", "abc", "evidence")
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
        sched.complete(conn, task["id"], f"owner-{route}", "abc", "ev")
        sched.review(conn, task["id"], "qg", True, "ok")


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
    sched.complete(conn, t["id"], "w1", "abc", "evidence")
    assert sched.review(conn, t["id"], "w1", True, "self")["ok"] is False
    r = sched.review(conn, t["id"], "qg", False, "evidence insufficient")
    assert r["rework"]
    row = conn.execute("SELECT status, attempts FROM tasks WHERE id=?",
                       (t["id"],)).fetchone()
    assert row["status"] == "pending" and row["attempts"] >= 1


def test_07_empty_queue_replenishes_from_backlog(tmp_path):
    conn = fresh(tmp_path)
    # Drain voice route queue completely.
    for _ in range(10):
        t = sched.claim(conn, "voice", "w1")
        if t is None:
            break
        sched.complete(conn, t["id"], "w1", "abc", "evidence")
        sched.review(conn, t["id"], "qg", True, "ok")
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
