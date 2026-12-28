"""scheduler-check-e 2026-12-28 guards: register/enqueue/
converge identity + reentrant exactness, payload strictness,
tick/run_at judgement, corrupt claimed rows never crash claim.
"""
from __future__ import annotations

import pytest

SECRET = "ghp_" + "A" * 30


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


async def _handler(**payload):
    return {}


def test_register_identity_and_reentrant_exact(tmp_path):
    sched = _sched(tmp_path)
    try:
        with pytest.raises(ValueError):
            sched.register("job", _handler, reentrant="false")
        for bad in ("job\u200b", SECRET, "x" * 5000, "", None, 123):
            with pytest.raises(ValueError):
                sched.register(bad, _handler)
        # Shadow spelling is the same handler identity.
        sched.register("ｊｏｂ", _handler, reentrant=True)
        assert sched.registered_jobs() == ["job"]
        job_id = sched.enqueue("job")
        row = sched._conn.execute(
            "SELECT job_name, reentrant FROM local_jobs WHERE id = ?",
            (job_id,)).fetchone()
        assert row == ("job", 1)
    finally:
        sched.close()


def test_enqueue_shadow_identities_one_job(tmp_path):
    sched = _sched(tmp_path)
    try:
        sched.register("job", _handler)
        first = sched.enqueue(
            "job", job_key="key1", concurrency_key="grp")
        # Fullwidth name/key/group: same job, idempotent return.
        assert sched.enqueue(
            "ｊｏｂ", job_key="ｋｅｙ1",
            concurrency_key="ｇｒｐ") == first
        with pytest.raises(ValueError):
            sched.enqueue("job", job_key="key1\u200b")
        with pytest.raises(ValueError):
            sched.enqueue("job\u200b")
        rows = sched._conn.execute(
            "SELECT job_key, job_name, concurrency_key"
            " FROM local_jobs").fetchall()
        assert rows == [("key1", "job", "grp")]
    finally:
        sched.close()


def test_enqueue_payload_strict_bounded_no_secret(tmp_path):
    sched = _sched(tmp_path)
    try:
        sched.register("job", _handler)
        job_id = sched.enqueue(
            "job", payload={"api_key": SECRET, "n": 1})
        stored = sched._conn.execute(
            "SELECT payload FROM local_jobs WHERE id = ?",
            (job_id,)).fetchone()[0]
        assert SECRET not in stored and '"n": 1' in stored
        for bad in ({"x": float("nan")}, {"x": object()},
                    {"x": "y" * 2_000_000}):
            with pytest.raises(ValueError):
                sched.enqueue("job", payload=bad)

        class EvilDict(dict):
            pass

        with pytest.raises(ValueError):
            sched.enqueue("job", payload=EvilDict(x=1))
    finally:
        sched.close()


def test_tick_and_run_at_judged(tmp_path):
    from src.tasks.local_scheduler import LocalScheduler

    for bad in ("5", True, 1e308, 10 ** 400, 0, -1, float("inf")):
        with pytest.raises(ValueError):
            LocalScheduler(
                str(tmp_path / "bad.db"), tick_seconds=bad,
                audit_sink=lambda *a: None)
    sched = _sched(tmp_path, tick_seconds=0.5)
    try:
        sched.register("job", _handler)
        for bad in ("9999-01-01T00:00:00", "0001-01-01T00:00:00",
                    SECRET, "banana"):
            with pytest.raises(ValueError) as exc:
                sched.enqueue("job", run_at=bad)
            assert SECRET not in str(exc.value)
        job_id = sched.enqueue(
            "job", run_at="2026-12-28T09:00:00+09:00")
        row = sched._conn.execute(
            "SELECT run_at FROM local_jobs WHERE id = ?",
            (job_id,)).fetchone()
        assert row == ("2026-12-28T00:00:00",)
    finally:
        sched.close()


def test_converge_exact_flags_and_keep(tmp_path):
    sched = _sched(tmp_path)
    try:
        sched.register("job", _handler)
        with pytest.raises(ValueError):
            sched.converge_singleton_job(
                "job", seed_job_key="seed1",
                seed_run_at="2026-12-28T00:00:00",
                reentrant="false")
        seeded = sched.converge_singleton_job(
            "ｊｏｂ", seed_job_key="ｓｅｅｄ1",
            seed_run_at="2026-12-28T00:00:00")
        assert seeded["seeded"] is True
        # keep_if returning "false" (truthy string) must not keep.
        again = sched.converge_singleton_job(
            "job", seed_job_key="seed2",
            seed_run_at="2026-12-28T00:00:00",
            keep_if=lambda job: "false")
        assert again["seeded"] is True
        assert again["cancelled_ids"] == [seeded["job_id"]]
        rows = sched._conn.execute(
            "SELECT job_key, job_name, reentrant FROM local_jobs"
            " WHERE status = 'pending'").fetchall()
        assert rows == [("seed2", "job", 0)]
    finally:
        sched.close()


def test_claim_corrupt_rows_never_crash(tmp_path):
    sched = _sched(tmp_path)
    try:
        sched.register("job", _handler)
        good = sched.enqueue(
            "job", job_key="good", concurrency_key="good-grp")
        sched._conn.execute(
            "INSERT INTO local_jobs (job_key, job_name, payload,"
            " status, run_at, attempts, max_attempts, created_at,"
            " updated_at) VALUES ('bad1', 'job', '{bad', 'pending',"
            " '2020-01-01T00:00:00', 'x', 'y',"
            " '2020-01-01T00:00:00', '2020-01-01T00:00:00')")
        claimed = sched._claim_due(5)
        by_key = {job["job_key"]: job for job in claimed}
        assert by_key["good"]["id"] == good
        # Corrupt payload row claims as unknown handler (dead-letter
        # path), never runs the real handler with garbage payload.
        assert by_key["bad1"]["job_name"] == ""
        assert by_key["bad1"]["payload"] == {}
        assert by_key["bad1"]["attempts"] == 1
        assert by_key["bad1"]["max_attempts"] == 1
    finally:
        sched.close()
