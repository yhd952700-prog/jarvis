"""health-next7 guards: missed-routines digest must not gate health.

Profile 2026-12-29 (isolated 19053, lazy routes): ready mark
17.63s, core-ready mark 24.11s (delta 6.48s), health 200 at
27.6s. On that yield path sits the missed-routines digest:
a synchronous ``src.tasks.routines`` import (1.30s isolated)
plus store scan, wrapped fail-safe ("digest failure must not
block gateway start") -- a pure notification summary, never a
boot gate. Under lazy routes it must run in a background
thread after the lifespan-ready event, like the other deferred
segments. Default (lazy off) stays synchronous. The boot
self-check (feeds /v1/startup.startup_check) and the executor
fence stay synchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_missed_routines_digest_deferred_under_lazy():
    assert 'name="jarvis-lazy-missed-digest"' in MAIN
    fn = MAIN.split("def _send_missed_digest", 1)[1].split(
        "jarvis-lazy-missed-digest", 1)[0]
    assert "send_missed_routines_digest" in fn
    seg = MAIN.split("def _deferred_missed_digest", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg  # timeout fallback, not a hard gate


def test_digest_default_stays_synchronous():
    # Lazy off must keep the old synchronous call on the yield path.
    seg = MAIN.split("jarvis-lazy-missed-digest", 1)[1][:600]
    assert "_send_missed_digest()" in seg


def test_boot_check_and_fence_stay_synchronous():
    assert "emit_startup_check(" in MAIN
    assert "attach_default_executor_fence()" in MAIN
    assert "jarvis-lazy-boot-check" not in MAIN
    assert "jarvis-lazy-fence" not in MAIN
