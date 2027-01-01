"""k6-load #5 regression: probe load self-queueing.

Run 53062366350 (20 VUs, health+ready, 30s): p95 900ms > 500ms
threshold, error rate 0.14%. Root causes, both in the probe path
itself (thresholds unchanged):

* liveness awaited three refresh-pool tasks sequentially per
  request -- even fresh snapshots queued behind the 3-worker
  refresh pool, so 20 concurrent health checks saturated it.
* readiness ran the full collection per request -- 20 concurrent
  ready checks queued on the 4-worker probe pool.

Fixes: liveness is a pure in-memory peek (stale/missing triggers
single-flight background refresh, startup pre-fills snapshots);
concurrent readiness calls coalesce onto one in-flight collection
(no TTL cache: completion invalidates, next round re-collects).
"""
import asyncio
import json
import threading
import time

from src.gateway import health as h


class _Req:
    def __init__(self, trace="t"):
        self.headers = {"X-Trace-ID": trace}
        self.app = type("A", (), {"state": type("S", (), {})()})()


def test_provider_peek_never_waits_and_refreshes_once(monkeypatch):
    import src.ai.providers as prov

    calls = []
    release = threading.Event()

    def slow_status():
        calls.append(1)
        release.wait(5)
        return {"type": "real", "mode": "live"}

    monkeypatch.setattr(prov, "ai_provider_status", slow_status)
    saved = (h._provider_snapshot, h._provider_snapshot_at,
             h._provider_refresh_in_flight)
    h._provider_snapshot, h._provider_snapshot_at = {}, 0.0
    h._provider_refresh_in_flight = False
    try:
        started = time.perf_counter()
        for _ in range(20):
            snap, _age = h._provider_snapshot_peek()
            assert snap["type"] == "unknown"  # honest, not fake-fresh
        assert time.perf_counter() - started < 0.5
        time.sleep(0.2)
        assert len(calls) == 1  # single-flight, no refresh pile-up
    finally:
        release.set()
        time.sleep(0.2)
        (h._provider_snapshot, h._provider_snapshot_at,
         h._provider_refresh_in_flight) = saved


def test_liveness_source_has_no_refresh_pool_await():
    import pathlib

    source = pathlib.Path(h.__file__).read_text(encoding="utf-8")
    start = source.index("async def liveness_probe")
    end = source.index("def _kernels_readiness")
    body = source[start:end]
    assert "_run_refresh" not in body
    assert "_provider_snapshot_peek()" in body
    assert "_dependency_snapshot_peek()" in body
    assert "_build_info_snapshot_peek()" in body


def test_readiness_concurrent_calls_coalesce(monkeypatch):
    calls = []

    def slow_payload(trace_id, **_kw):
        calls.append(1)
        time.sleep(0.3)
        return {"status": "ready", "trace_id": trace_id,
                "checks": {}}, 200

    monkeypatch.setattr(h, "_readiness_payload_sync", slow_payload)

    async def run_all():
        return await asyncio.gather(*[
            h.readiness_probe(_Req(f"trace-{i}")) for i in range(20)])

    started = time.perf_counter()
    responses = asyncio.run(run_all())
    elapsed = time.perf_counter() - started
    assert len(calls) == 1, f"20 concurrent ready ran {len(calls)} collections"
    assert elapsed < 1.0
    for i, resp in enumerate(responses):
        assert resp.status_code == 200
        body = json.loads(resp.body)
        assert body["trace_id"] == f"trace-{i}"  # no trace cross-talk

    # No TTL cache: after completion the next call re-collects.
    asyncio.run(h.readiness_probe(_Req("again")))
    assert len(calls) == 2
