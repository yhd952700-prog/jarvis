"""persistence-check 2026-12-27 guards: avatar persistence residual.

Probe-proven defects: container/None db_path str()-ified into a
repr filename (secret rides status), garbage clock accepted and
inf/nan/str now persisted or purging journal on compact, tampered
snapshot crashing status(), applied='false' replaying a rejected
event, huge-digit meta next_seq crashing restore, tampered export
crashing compact, tampered record shapes crashing mid-transaction
with no rollback (partial row committed by the next record).
Judgement sole authority: src/common/mascot_value.py.
"""
import math

import pytest

from src.avatar_state.engine import AvatarEvent, AvatarStateEngine
from src.avatar_state.persistence import AvatarStateStore

UUID1 = "11111111-1111-4111-8111-111111111111"
UUID2 = "22222222-2222-4222-8222-222222222222"


@pytest.fixture(autouse=True)
def _ts_cores():
    """Real TS duration/size cores via resident transport (same
    harness conftest installs; needed under --noconftest)."""
    import shutil
    if not shutil.which("node"):
        yield
        return
    import src.dual_engine.duration_value_judgement as duration
    import src.dual_engine.size_value_judgement as size
    duration.default_client = lambda: duration.resident_test_client()
    size.default_client = lambda: size.resident_test_client()
    yield


def _store(tmp_path, name="s.db", **kw):
    return AvatarStateStore(str(tmp_path / name), **kw)


def test_db_path_and_clock_judged(tmp_path):
    for bad in ({"secret": "x"}, None, 12345, "", "a\nb", ["x"]):
        with pytest.raises(ValueError):
            AvatarStateStore(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        _store(tmp_path, clock="nope")  # type: ignore[arg-type]
    # Garbage clock readings never persist: fall back to real time.
    for i, reading in enumerate((math.inf, math.nan, "123", True, 1e30)):
        store = _store(tmp_path, f"c{i}.db", clock=lambda r=reading: r)
        engine = AvatarStateEngine()
        store.attach(engine)
        engine.apply(AvatarEvent(agent_id="a1", type="tool.start"))
        rows = store._conn.execute(
            "SELECT timestamp, recorded_at FROM events").fetchall()
        assert len(rows) == 1
        assert all(math.isfinite(v) and v < 253402300800 for v in rows[0])
        store.close()


def test_status_tampered_snapshot(tmp_path):
    store = _store(tmp_path)
    store._conn.execute(
        "INSERT INTO snapshot VALUES (1,'{}','abc','xyz')")
    store._conn.commit()
    status = store.status()
    assert status["snapshot_seq"] is None
    assert status["snapshot_at"] is None
    store._conn.execute(
        "UPDATE snapshot SET max_seq=1.5, created_at='inf'")
    store._conn.commit()
    status = store.status()
    assert status["snapshot_seq"] is None
    assert status["snapshot_at"] is None
    store.close()


def test_restore_applied_flag_and_meta(tmp_path):
    store = _store(tmp_path)
    # Rejected event stored with applied='false' text must not replay.
    store._conn.execute(
        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (UUID1, 1, "a1", "tool.start", None, None, None, 1000.0,
         "{}", "false", "x", 1000.0))
    store._conn.execute(
        "INSERT INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (UUID2, 2, "a1", "tool.start", None, None, None, 1001.0,
         "{}", 1, "x", 1001.0))
    store._conn.execute(
        "INSERT INTO meta VALUES ('next_seq', ?)", ("9" * 5000,))
    store._conn.commit()
    engine = AvatarStateEngine()
    info = store.restore_into(engine)
    assert info["journal_rows_replayed"] == 1
    assert info["next_seq"] >= 3
    store.close()


def test_compact_tampered_export_and_inf_clock(tmp_path):
    store = _store(tmp_path, clock=lambda: math.inf)
    engine = AvatarStateEngine()
    store.attach(engine)
    engine.apply(AvatarEvent(agent_id="a1", type="tool.start"))
    result = store.compact(engine)
    # inf now must not purge the just-recorded row nor stamp inf.
    assert result["remaining_rows"] == 1
    snap = store._conn.execute(
        "SELECT created_at FROM snapshot WHERE id=1").fetchone()
    assert math.isfinite(snap[0])
    store.close()

    class FakeEngine:
        def prune_terminal(self, _x):
            pass

        def export_state(self):
            return {"next_seq": "abc", "seen_event_ids": "abc"}

    store2 = _store(tmp_path, "c2.db")
    result = store2.compact(FakeEngine())  # type: ignore[arg-type]
    assert result["snapshot_seq"] == 0
    state = store2._conn.execute(
        "SELECT state FROM snapshot WHERE id=1").fetchone()[0]
    assert '"seen_event_ids": []' in state
    store2.close()


def test_record_tampered_rolls_back(tmp_path):
    store = _store(tmp_path)
    engine = AvatarStateEngine()
    store.attach(engine)
    event = AvatarEvent(agent_id="a1", type="tool.start")
    result = engine.apply(event)
    assert store.status()["journal_rows"] == 1
    # Tampered seq: neutral failure, no partial row, error counted.
    object.__setattr__(event, "event_id", UUID2)
    object.__setattr__(event, "seq", "7")
    with pytest.raises((TypeError, ValueError)):
        store.record(event, result)
    assert store.status()["journal_rows"] == 1
    # Tampered payload object: same.
    object.__setattr__(event, "seq", 50)
    object.__setattr__(event, "payload", {"k": object()})
    with pytest.raises((TypeError, ValueError)):
        store.record(event, result)
    # Next good record must not commit earlier partial rows.
    object.__setattr__(event, "payload", {})
    object.__setattr__(event, "seq", 51)
    store.record(event, result)
    seqs = [r[0] for r in store._conn.execute(
        "SELECT seq FROM events ORDER BY seq")]
    assert seqs == [1, 51]
    assert store.status()["record_errors"] >= 2
    store.close()
