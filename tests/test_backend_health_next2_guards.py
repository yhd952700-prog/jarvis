"""health-next2 guards: legacy-memory migration must not gate health.

Profile 2026-12-29 (isolated 19053, lazy routes, load~7.8): health
26.4s, largest lifespan delta was the legacy-memory segment
(13.78s -> 18.54s, +4.76s) synchronous before yield. The migration
is idempotent, lock-guarded, fail-open and retried on first memory
access (account_memory._connect), so under lazy routes it must run
in a background thread after the lifespan-ready event, exactly like
alert wiring. Default (lazy off) stays synchronous.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "src/gateway/main.py").read_text(encoding="utf-8")


def test_legacy_memory_migration_deferred_under_lazy():
    assert 'name="jarvis-lazy-legacy-memory"' in MAIN
    fn = MAIN.split("def _migrate_legacy_memory", 1)[1].split(
        "jarvis-lazy-legacy-memory", 1)[0]
    assert "ensure_legacy_memory_migrated" in fn


def test_legacy_memory_thread_waits_for_ready_event():
    seg = MAIN.split("def _deferred_legacy_memory", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg  # timeout fallback, not a hard gate


def test_kernel_lifecycle_deferred_under_lazy():
    # Deferring legacy-memory alone just shifts the heavy import chain
    # to the kernels._registry import (+4.91s measured); both must move.
    assert 'name="jarvis-lazy-kernels"' in MAIN
    fn = MAIN.split("def _drive_kernel_lifecycle", 1)[1].split(
        "jarvis-lazy-kernels", 1)[0]
    assert "initialize_all" in fn
    seg = MAIN.split("def _deferred_kernel_lifecycle", 1)[1].split(
        "threading.Thread(", 1)[0]
    assert "routes_start_event" in seg
    assert ".wait(" in seg
