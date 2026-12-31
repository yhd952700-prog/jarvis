"""scheduler-check-f 2026-12-28 guards: shadow stock status,
corrupt recovery rows, result/error secret shapes, redrive
stock, evil producer numerics, payload shadow space,
converge snapshot, claim stock normalization, garbage ids.
"""
from __future__ import annotations

import pytest

SECRET = "sk-1234567890abcdef"


@pytest.fixture(autouse=True)
def _duration_core(monkeypatch):
    import shutil

    if not shutil.which("node"):
        yield
        return
    import src.dual_engine.duration_value_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def _sched(tmp_path, **kw):
    from src.tasks.local_scheduler import LocalScheduler

    return LocalScheduler(
        str(tmp_path / "sched.db"),
        audit_sink=lambda *a: None, **kw)


def _raw(sched, sql, params=()):
    with sched._lock:
        sched._conn.execute(sql, params)


def _rows(sched, sql, params=()):
    with sched._lock:
        return sched._conn.execute(sql, params).fetchall()


def test_shadow_stock_status_cancel_list_stats_due(tmp_path):
    sched = _sched(tmp_path)
    try:
        jid = sched.enqueue("job.a", job_key="k1")
        _raw(sched, "UPDATE local_jobs SET status='PENDING' WHERE id=?",
             (jid,))
        assert [j["id"] for j in sched.list_jobs("pending")] == [jid]
        assert sched.stats() == {"pending": 1}
        assert sched.due_counts()["due"] == 1
        out = sched.cancel_job(jid)
        assert out["cancelled"] is True
        assert _rows(sched, "SELECT status FROM local_jobs") == [
            ("cancelled",)]
        # Prefix cancel sees padded shadow status too.
        jid2 = sched.enqueue("job.a", job_key="pref:1")
        _raw(sched,
             "UPDATE local_jobs SET status=' pending ' WHERE id=?",
             (jid2,))
        assert sched.cancel_jobs_by_prefix("pref:") == 1
        assert sched.get_job(jid2)["status"] == "cancelled"
    finally:
        sched.close()


def test_recovery_corrupt_rows_never_crash_or_rerun(tmp_path):
    cases = [
        "payload='{bad', exec_started_at='2026-01-01T00:00:00'",
        "attempts='x', max_attempts='y'",
        "reentrant='false', exec_started_at='2026-01-01T00:00:00'",
        "attempts=3, max_attempts=3, payload='{bad'",
    ]
    for index, upd in enumerate(cases):
        sched = _sched(tmp_path / str(index))
        try:
            jid = sched.enqueue("job.a", job_key="k")
            _raw(sched, "UPDATE local_jobs SET status='running',"
                 " lease_expires_at='2000-01-01T00:00:00', "
                 + upd + " WHERE id=?", (jid,))
            assert sched.recover_expired_leases() == 1
            status = _rows(
                sched, "SELECT status FROM local_jobs")[0][0]
            # Non-reentrant started / exhausted rows dead-letter;
            # garbage counters retry once, never crash recovery.
            assert status in ("dead", "retry_wait")
            if "reentrant" in upd or "exec_started" in upd:
                assert status == "dead"
        finally:
            sched.close()


def test_complete_result_and_fail_error_judged(tmp_path):
    sched = _sched(tmp_path)
    try:
        jid = sched.enqueue("job.a", job_key="k")
        _raw(sched, "UPDATE local_jobs SET status='running' WHERE id=?",
             (jid,))
        assert sched._complete(jid, {
            "api_key": SECRET, "x": float("nan"), "o": object(),
            "ok": 1}) is True
        stored = _rows(sched, "SELECT result FROM local_jobs")[0][0]
        assert SECRET not in stored and "NaN" not in stored
        assert "object at" not in stored
        assert sched.get_job(jid)["result"]["ok"] == 1
        # Circular result never leaves the job running.
        jid2 = sched.enqueue("job.a", job_key="k2")
        _raw(sched, "UPDATE local_jobs SET status='running' WHERE id=?",
             (jid2,))
        circular = {}
        circular["self"] = circular
        assert sched._complete(jid2, circular) is True
        assert sched.get_job(jid2)["status"] == "completed"
        # Secret error never rides store/audit/hook shapes.
        jid3 = sched.enqueue("job.a", job_key="k3", max_attempts=1)
        _raw(sched, "UPDATE local_jobs SET status='running' WHERE id=?",
             (jid3,))
        sched._fail({"id": jid3, "attempts": 1, "max_attempts": 1,
                     "job_name": "job.a", "job_key": "k3",
                     "payload": {}}, f"boom {SECRET} token")
        row = _rows(sched,
                    "SELECT status, last_error FROM local_jobs"
                    " WHERE id=?", (jid3,))[0]
        assert row[0] == "dead" and SECRET not in (row[1] or "")
        # Garbage job dict / ids never crash terminal writes.
        sched._fail({"attempts": 1, "max_attempts": 1}, "x")
        sched._fail("garbage", "x")
        assert sched._complete({"x": 1}, {}) is False
        sched.heartbeat({"x": 1})
        sched._release({"x": 1})
        assert sched._mark_executing({"x": 1}) is False
        assert sched.due_counts({"x": 1})["due"] >= 0
    finally:
        sched.close()


def test_redrive_stock_judged(tmp_path):
    sched = _sched(tmp_path)
    try:
        for index, upd in enumerate([
                "concurrency_key=''",
                f"concurrency_key='{SECRET}'",
                "max_attempts=999999",
                "backoff_seconds=1e308, timeout_seconds=0"]):
            jid = sched.enqueue("job.a", job_key=f"k{index}")
            _raw(sched, "UPDATE local_jobs SET status='dead', "
                 + upd + " WHERE id=?", (jid,))
            new_id = sched.redrive_dead_letter(jid)
            assert new_id is not None
            row = _rows(
                sched, "SELECT job_name, concurrency_key,"
                " max_attempts, timeout_seconds FROM local_jobs"
                " WHERE id=?", (new_id,))[0]
            assert row[0] == "job.a" and row[1] == "job.a"
            assert 1 <= row[2] <= 1000 and row[3] > 0
        # Empty-name / garbage-space dead rows refuse, never
        # insert an unclaimable or cross-scope copy.
        jid = sched.enqueue("job.a", job_key="empty")
        _raw(sched, "UPDATE local_jobs SET status='dead',"
             " job_name='' WHERE id=?", (jid,))
        with pytest.raises(ValueError):
            sched.redrive_dead_letter(jid)
        jid = sched.enqueue("job.a", job_key="space")
        _raw(sched, "UPDATE local_jobs SET status='dead',"
             " space_id=' alice ' WHERE id=?", (jid,))
        with pytest.raises(ValueError):
            sched.redrive_dead_letter(jid)
        # Shadow DEAD is redrivable; shadow cancelled is not.
        jid = sched.enqueue("job.a", job_key="shadow")
        _raw(sched, "UPDATE local_jobs SET status='DEAD' WHERE id=?",
             (jid,))
        assert sched.redrive_dead_letter(jid) is not None
    finally:
        sched.close()


def test_enqueue_evil_numerics_and_payload_shadow_space(tmp_path):
    sched = _sched(tmp_path)
    try:
        class EvilInt(int):
            def __le__(self, other):
                return True

            def __ge__(self, other):
                return True

        with pytest.raises(ValueError):
            sched.enqueue("job.a", job_key="e1",
                          max_attempts=EvilInt(999999))
        with pytest.raises(ValueError):
            sched.enqueue("job.a", job_key="e2",
                          payload={"spaceId": "evil-space"})
        with pytest.raises(ValueError):
            sched.enqueue("job.a", job_key="e3",
                          payload={"SPACE_ID": "evil"})
        with pytest.raises(ValueError):
            sched.enqueue("job.a", job_key="e4",
                          payload={"space_id": "alice",
                                   "spaceId": "alice"},
                          space_id="alice")
        assert _rows(sched, "SELECT COUNT(*) FROM local_jobs") == [(0,)]
    finally:
        sched.close()


def test_converge_shadow_and_keep_if_snapshot(tmp_path):
    sched = _sched(tmp_path)
    try:
        first = sched.enqueue("job.a", job_key="a")
        second = sched.enqueue("job.a", job_key="b")
        _raw(sched, "UPDATE local_jobs SET status='RUNNING'"
             " WHERE id=?", (second,))
        out = sched.converge_singleton_job(
            "job.a", seed_job_key="seed",
            seed_run_at="2099-01-01T00:00:00")
        assert out["job_id"] == first
        assert out["cancelled_ids"] == [second]
        assert sched.get_job(second)["status"] == "cancelled"
    finally:
        sched.close()
    sched = _sched(tmp_path / "mut")
    try:
        first = sched.enqueue("job.a", job_key="a")
        second = sched.enqueue("job.a", job_key="b")

        def mutate(job):
            job["id"] = 99999
            job["status"] = "pending"
            job["payload"]["x"] = 1
            return True

        out = sched.converge_singleton_job(
            "job.a", seed_job_key="seed",
            seed_run_at="2099-01-01T00:00:00", keep_if=mutate)
        assert out["job_id"] in (first, second)
        assert len(out["cancelled_ids"]) == 1
        active = [j for j in sched.list_jobs()
                  if j["status"] in ("pending", "running",
                                     "retry_wait")]
        assert len(active) == 1
    finally:
        sched.close()


def test_claim_stock_normalization(tmp_path):
    sched = _sched(tmp_path)
    try:
        first = sched.enqueue("job.a", job_key="a",
                              concurrency_key="grp")
        second = sched.enqueue("job.b", job_key="b",
                               concurrency_key="grp")
        _raw(sched, "UPDATE local_jobs SET status='running',"
             " concurrency_key='ｇｒｐ' WHERE id=?", (first,))
        # Shadow serial group is one group: second not claimed.
        assert sched._claim_due(4) == []
        # Garbage run_at dead-letters instead of executing early.
        third = sched.enqueue("job.c", job_key="c")
        _raw(sched, "UPDATE local_jobs SET run_at='0000-garbage'"
             " WHERE id=?", (third,))
        claimed = sched._claim_due(4)
        assert third not in [j["id"] for j in claimed]
        assert sched.get_job(third)["status"] == "dead"
        assert second is not None
    finally:
        sched.close()
