"""health-next guards: deferred routes must not starve lifespan/health.

Profile 2026-12-29: ready mark 26.6s with route-registration marks
interleaved through lifespan -- the jarvis-lazy-routes thread starts in
get_app (before lifespan) and its imports compete for the GIL with the
synchronous lifespan stages that gate uvicorn serving /v1/health.
Deferred registration must wait for the lifespan-ready event (set just
before yield), with a timeout fallback so get_app-without-lifespan
still registers routes eventually.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_deferred_routes_wait_for_lifespan_event():
    assert "routes_start_event" in MAIN
    deferred = MAIN.split("def _deferred_routes", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in deferred
    assert ".wait(" in deferred  # timeout fallback, not a hard gate


def test_lifespan_sets_routes_event_before_yield():
    before_yield = MAIN.split("yield  # App runs here", 1)[0]
    assert "routes_start_event" in before_yield
    assert ".set()" in before_yield.rsplit("routes_start_event", 1)[1][:200]
