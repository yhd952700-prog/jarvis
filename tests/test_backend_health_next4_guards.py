"""health-next4 guards: pool warming must not gate health under lazy.

Profile 2026-12-29 (isolated 19053, lazy routes, load~9-11): health
14.2-17.3s, ready mark 9.5-11.9s. Lifespan-entry delta (uvicorn.run
mark -> lifespan mark) 0.92-1.28s contains install_nonblocking
(D-1 guard, must stay synchronous before any request), probe-pool
warm (4 Thread.start on the loop thread) and
``await warm_default_executor()`` (barrier gather awaited before
yield). Warming is fail-open enhancement, never a boot precondition:
under lazy routes it must run off the yield path (probe pool in a
thread, default executor as a task), with an honest startup mark.
Default (lazy off) stays synchronous/awaited, byte-identical.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_pool_warm_deferred_under_lazy():
    assert 'name="jarvis-lazy-pool-warm"' in MAIN
    seg = MAIN.split("def _warm_probe_pool", 1)[1].split(
        "_startup_mark(\"lifespan 启动开始\")", 1)[0]
    assert "_lazy_routes_enabled()" in seg
    assert "warm_probe_pool" in seg
    assert "warm_default_executor" in seg
    assert "create_task" in seg  # default executor not awaited pre-yield
    assert "线程池预热延后后台（lazy）" in MAIN


def test_default_mode_still_awaits_warm():
    # Lazy off: original synchronous probe warm + awaited executor warm.
    assert "await warm_default_executor()" in MAIN


def test_d1_guard_stays_synchronous():
    assert "install_nonblocking_worker_start()" in MAIN
    assert "jarvis-lazy-nonblocking" not in MAIN
    # D-1 install still precedes the pool-warm branch.
    assert MAIN.index("install_nonblocking_worker_start()") < MAIN.index(
        "jarvis-lazy-pool-warm")
