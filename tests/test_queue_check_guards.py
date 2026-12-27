"""queue-check guards 20261226: queue shapes fail-closed."""
import math

from src.gateway.a2a import FileWriteQueue
from src.knowledge.ingest_jobs import IngestJobManager, _Job


def test_file_write_queue_timeout_and_path():
    for bad in (math.nan, math.inf, -1, "false", True, [], None):
        q = FileWriteQueue(bad)
        assert 0 < q.timeout_seconds <= 3600
    q = FileWriteQueue(5)
    assert q.write_queued(["x"], lambda: 1)["ok"] is False
    assert q.write_queued("", lambda: 1)["ok"] is False
    assert q.write_queued("a.txt", "not-callable")["ok"] is False
    assert q.waiting_count(["x"]) == 0
    assert q.write_queued("a.txt", lambda: 7)["result"] == 7


def test_ingest_cap_and_id_shapes():
    for bad in (math.nan, "false", True, -5, 0, 10**9, []):
        m = IngestJobManager(max_queued=bad)
        assert 1 <= m._max_queued <= 10000
        m.shutdown()
    m = IngestJobManager(max_queued=5)
    assert m.get(["x"]) is None
    assert m.cancel(["x"]) is None
    assert m.wait(["x"], timeout="x") is None
    assert m.wait("missing", timeout=math.inf) is None
    m.shutdown()


def test_ingest_submit_shapes_no_repr_identity():
    m = IngestJobManager(max_queued=5)
    snap = m.submit_file(b"hi", ["f.txt"], metadata=[("token", "s")],
                         allow_low_quality="false",
                         owner_account_id=["a"], space_id={"s": 1})
    assert snap["owner_account_id"] == ""
    assert snap["space_id"] == ""
    assert snap["file_name"] is None
    assert snap["allow_low_quality"] is False
    m.shutdown()


def test_job_snapshot_cleans_mutated_garbage():
    j = _Job(job_id=["x"], document_id="d", owner_account_id=["a"],
             total_pages=-1, total_chunks=math.nan,
             quality={"token": "s", "ok": 1},
             result={"token": "s", "chunks": 2},
             allow_low_quality="false", cancel_requested="false")
    snap = j.snapshot()
    assert snap["job_id"] == ""
    assert snap["owner_account_id"] == ""
    assert snap["total_pages"] == 0
    assert snap["total_chunks"] == 0
    assert snap["quality"] == {"ok": 1}
    assert snap["result"] == {"chunks": 2}
    assert snap["allow_low_quality"] is False
    assert snap["cancel_requested"] is False
