"""Dual-engine ledger drilldown core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.ledger_drilldown import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.ledger_drilldown as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


ROWS = [
    {"actor": "Mia", "model": "m1", "key_id": "k1",
     "session_id": "s1", "correlation_id": "c1",
     "created_at": "2026-12-01", "tokens_in": 100,
     "tokens_out": 50, "total_tokens": 0, "pricing_status": "priced"},
    {"actor": "Mia", "model": "m2", "key_id": "k2",
     "session_id": "s2", "correlation_id": "c2",
     "created_at": "2026-12-03", "tokens_in": 10,
     "tokens_out": 5, "total_tokens": 300,
     "pricing_status": "unknown"},
    {"actor": "Chloe", "model": "m1", "key_id": "k1",
     "session_id": "s1", "correlation_id": "c9",
     "created_at": "2026-12-02", "tokens_in": 1,
     "tokens_out": 2, "total_tokens": None,
     "pricing_status": "priced"},
]


def test_drilldown_judge_through_ts_core(ts_core):
    from src.ai import ops_console as ops

    view = ops.drilldown(usage_rows=ROWS, bot="Mia",
                         since="2026-12-02")
    assert view["count"] == 1
    assert view["total_tokens"] == 300
    assert view["items"][0]["model"] == "m2"
    assert view["filters"]["bot"] == "Mia"
    by_task = ops.drilldown(usage_rows=ROWS, task="s1", limit=1)
    assert by_task["count"] == 1
    assert by_task["total_tokens"] == 150
    capped = ops.drilldown(usage_rows=ROWS, limit=0)
    assert capped["count"] == 1


def test_drilldown_conversion_error_propagates(ts_core):
    from src.ai import ops_console as ops

    bad = [dict(ROWS[0], total_tokens="nope")]
    with pytest.raises(ValueError, match="conversion failed"):
        ops.drilldown(usage_rows=bad)
    with pytest.raises(ValueError, match="conversion failed"):
        ops.drilldown(usage_rows=ROWS, limit="nope")
    # Bad limit is never evaluated when nothing is kept.
    empty = ops.drilldown(usage_rows=ROWS, bot="Nobody", limit="nope")
    assert empty["count"] == 0


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.ledger_drilldown import (
        LedgerDrilldownRefusalError,
    )

    with pytest.raises(LedgerDrilldownRefusalError):
        ts_core.call("judge", "global_legacy", {"space_id": "other-space"})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.ledger_drilldown as contract
    from src.ai import ops_console as ops

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        ops.drilldown(usage_rows=ROWS)
