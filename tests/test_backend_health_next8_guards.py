"""health-next8 guards: startup-check emit must not gate health.

Profile 2026-12-29 (isolated 19053, lazy routes): ready mark
15.16s, core-ready 16.02s, health 200 at 19.4s. Between the
ready mark and the deferred-digest mark sat 0.86s, dominated by
the synchronous startup-check emit: it imports
conversation_store / model_hub.store / console_static and runs
writability probes on the yield path, wrapped fail-safe ("自检
失败不能影响服务") -- a diagnostic log line, never a boot gate.
Under lazy routes it must run in a background thread after the
lifespan-ready event, like the other deferred segments, and
still populate /v1/startup.startup_check. Default (lazy off)
stays synchronous. The executor fence stays synchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_startup_check_deferred_under_lazy():
    assert 'name="jarvis-lazy-startup-check"' in MAIN
    fn = MAIN.split("def _emit_startup_check", 1)[1].split(
        "jarvis-lazy-startup-check", 1)[0]
    assert "emit_startup_check(" in fn
    assert "emit_startup_degraded()" in fn
    seg = MAIN.split("def _deferred_startup_check", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg  # timeout fallback, not a hard gate


def test_startup_check_default_stays_synchronous():
    # Lazy off must keep the old synchronous emit on the yield path.
    seg = MAIN.split("jarvis-lazy-startup-check", 1)[1][:600]
    assert "_emit_startup_check()" in seg


def test_fence_stays_synchronous():
    assert "attach_default_executor_fence()" in MAIN
    assert "jarvis-lazy-fence" not in MAIN
