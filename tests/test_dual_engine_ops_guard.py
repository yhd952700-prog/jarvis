"""Dual-engine ops guard core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.ops_guard import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.ops_guard as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_owner_clean_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    ops.assert_owner_clean({"ok": [{"fine": 1}], "n": 2})
    with pytest.raises(ValueError, match="forbidden owner-facing key: latency_ms"):
        ops.assert_owner_clean({"nested": [{"latency_ms": 12}]})
    # Non-dict/list payloads and tuples are not traversed.
    ops.assert_owner_clean(({"latency_ms": 1},))
    ops.assert_owner_clean("latency_ms")


def test_export_format_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    rows = [{"actor": "bot-a", "model": "m", "total_tokens": 3}]
    csv_out = ops.export_drilldown("CSV", usage_rows=rows)
    assert csv_out["format"] == "csv"
    assert csv_out["content_type"] == "text/csv"
    json_out = ops.export_drilldown(" csv", usage_rows=rows)
    assert json_out["format"] == "json"


def test_batch_merger_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    calls = []

    def caller(prompts):
        calls.append(list(prompts))
        return [p.upper() for p in prompts]

    merger = ops.BatchMerger(caller, max_batch=3)
    assert merger.add("a") is None
    assert merger.add("b") is None
    assert merger.pending == 2
    assert merger.add("c") == ["A", "B", "C"]
    assert calls == [["a", "b", "c"]]
    assert merger.flush() == []
    clamped = ops.BatchMerger(caller, max_batch=0)
    assert clamped.add("x") == ["X"]
    bad = ops.BatchMerger(lambda prompts: ["only"], max_batch=2)
    bad.add("a")
    with pytest.raises(ValueError, match="one result per prompt"):
        bad.add("b")


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.ops_guard import OpsGuardRefusalError

    with pytest.raises(OpsGuardRefusalError):
        ts_core.call("export_format", "global_legacy",
                     {"space_id": "other-space", "fmt_text": "csv"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.ops_guard as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ops.assert_owner_clean({"ok": 1})
    with pytest.raises(RuntimeError):
        ops.export_drilldown("csv", usage_rows=[])
    with pytest.raises(RuntimeError):
        ops.BatchMerger(lambda p: p, max_batch=2)
