"""checkpoint-check 2026-12-26 guards (docs/CHECKPOINT-CHECK-20261226.md)."""
import json

import pytest

from src.common.checkpoint_value import (
    checkpoint_payload_or_none, item_id_or_none, positive_int_or_none)
from src.reliability.checkpointer import (
    BackgroundVerifier, CheckpointStats, estimate_verify_seconds)
from src.tasks.checkpoint import (
    CheckpointCorruptError, CheckpointedBatch, checkpoint_interval_from_env)


def test_authority_shapes():
    assert positive_int_or_none(5, high=10) == 5
    for bad in (True, 1.5, "5", 0, -1, 11, None):
        assert positive_int_or_none(bad, high=10) is None
    assert item_id_or_none("item-1") == "item-1"
    for bad in (1, True, None, ["x"], "", "a\nb", "x" * 3000):
        assert item_id_or_none(bad) is None
    good = {"version": 1, "scope": "batch", "interval": 10,
            "completed_count": 1, "completed_ids_sha256": "a" * 64,
            "last_id": "a", "output_bytes": 33,
            "updated_at": "2026-12-26T00:00:00+00:00"}
    assert checkpoint_payload_or_none(good, scope="batch") == good
    for patch in ({"version": True}, {"scope": "OTHER"},
                  {"interval": "garbage"}, {"completed_count": True},
                  {"output_bytes": -1}, {"last_id": ["x"]},
                  {"completed_ids_sha256": "zz"}, {"updated_at": 123}):
        assert checkpoint_payload_or_none(
            {**good, **patch}, scope="batch") is None


def test_batch_constructor_and_env_judged(tmp_path, monkeypatch):
    out = str(tmp_path / "o.jsonl")
    for kw in (dict(interval=True), dict(interval=1.5),
               dict(interval="x"), dict(interval=10 ** 9),
               dict(scope=["x"]), dict(scope="a\nb"),
               dict(lock_timeout_seconds=float("nan")),
               dict(lock_timeout_seconds=-1),
               dict(lock_timeout_seconds="x")):
        with pytest.raises(ValueError):
            CheckpointedBatch(out, **kw)
    monkeypatch.setenv("JARVIS_CHECKPOINT_INTERVAL", "999999999999")
    assert checkpoint_interval_from_env() == 100
    monkeypatch.setenv("JARVIS_CHECKPOINT_INTERVAL", "25")
    assert checkpoint_interval_from_env() == 25
    monkeypatch.delenv("JARVIS_CHECKPOINT_INTERVAL")
    assert checkpoint_interval_from_env(default=True) == 100


def test_batch_items_and_result_judged(tmp_path):
    out = str(tmp_path / "o.jsonl")
    batch = CheckpointedBatch(out, interval=10)
    with pytest.raises(ValueError):
        batch.run("ab", lambda i: {"ok": 1})  # bare string is not items
    with pytest.raises(ValueError):
        batch.run([["x"]], lambda i: {"ok": 1})
    with pytest.raises(ValueError):
        batch.run(["x", "y"],
                  lambda i: {"s": {1, 2}} if i == "y" else {"ok": 1})
    # The valid first row is checkpointed, so resume is not corrupt.
    records = CheckpointedBatch(out, interval=10).run(
        ["x", "y"], lambda i: {"ok": 1})
    assert [r["id"] for r in records] == ["x", "y"]


def test_batch_stored_rows_and_checkpoint_judged(tmp_path):
    out = tmp_path / "o.jsonl"
    out.write_text(json.dumps({"id": 1, "result": {}}) + "\n")
    with pytest.raises(CheckpointCorruptError):
        CheckpointedBatch(str(out), interval=10).rebuild_checkpoint()
    out2 = str(tmp_path / "p.jsonl")
    CheckpointedBatch(out2, interval=10, scope="mine").run(
        ["a"], lambda i: {"ok": 1})
    cp = tmp_path / "p.jsonl.checkpoint.json"
    payload = json.loads(cp.read_text())
    payload.update(version=True, scope="OTHER", interval="garbage")
    cp.write_text(json.dumps(payload))
    with pytest.raises(CheckpointCorruptError):
        CheckpointedBatch(out2, interval=10, scope="mine").verify()


def test_checkpointer_constructor_and_stats_judged():
    for kw in (dict(segment_events="5000"), dict(segment_events=1.9),
               dict(segment_events=-5), dict(segment_events=True),
               dict(segment_events=10 ** 9),
               dict(rolling_every_n_ticks="x"),
               dict(rolling_every_n_ticks=0), dict(daemon="false")):
        with pytest.raises(ValueError):
            BackgroundVerifier(lambda: None, **kw)
    stats = CheckpointStats()
    stats.record_incremental({"events_checked": "abc",
                              "segment_verified": "false"})
    stats.record_incremental({"events_checked": -10})
    stats.record_rolling({"events_reverified": [1], "failures": "x"})
    stats.record_status(["x"])
    snap = stats.snapshot()
    assert snap["events_verified"] == 0
    assert snap["events_reverified"] == 0
    assert snap["segment_failures"] == 3
    assert snap["last_status"] == "failed"
    assert estimate_verify_seconds("x") == 0.0
    assert estimate_verify_seconds(-5) == 0.0
    assert estimate_verify_seconds(5000) == pytest.approx(0.15)


def test_checkpointer_tick_no_false_green():
    class Store:
        def verify_incremental(self, max_events):
            return {"events_checked": 1, "segment_verified": True,
                    "new_checkpoint_id": 1}

        def verification_coverage(self):
            return {"uncovered_events": -1, "invalid_checkpoint_count": -1,
                    "rooted_at_genesis": "false", "checkpoint_count": 1}

    out = BackgroundVerifier(lambda: Store()).tick()
    assert out["status"] == "degraded"
