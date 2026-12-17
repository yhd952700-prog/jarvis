"""Reusable quiesce for tests that assert on global audit write-health.

Why this exists: the audit write-health watermarks are process-global
(not per-store), so a background writer left over from an earlier test
-- a workflow resume thread still appending after
``apply_approval_decision`` returned, plugin auto-start, any future
background appender -- inflates ``inflight`` in the next test even
though that test swapped in an isolated store (observed
``blocked 2 == 1`` / ``idle 1 == 0`` in the n full-regression fr-00
batch).

The first fix waited only for ``workflow-*`` threads to die. That is
fragile in both directions:

* it misses every writer whose thread name does not match the prefix;
* it also matches ``workflow-scheduler``, a long-lived daemon that
  never dies, so the fixture burned its whole timeout and then
  proceeded unquiesced anyway.

This helper therefore quiesces on the *observable write path*, not on
thread names alone. Both conditions must hold:

1. no finite background-writer thread (known prefixes, minus known
   long-lived daemons) is alive; and
2. the write-health state is quiet: ``inflight == 0`` and the
   ``attempted`` counter does not move for a whole quiet window --
   this catches writers of any name that are actively appending.

The wait is bounded and returns a structured result; callers assert on
it so a genuinely unquiesced process fails loudly with the offending
thread names instead of flaking later on an inflated count.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional, Sequence

#: Finite background audit writers spawned by production code. Extend
#: here (one place) when a new background appender appears; the
#: quiet-window condition below covers writers not yet listed.
FINITE_WRITER_PREFIXES: tuple[str, ...] = ("workflow-", "plugin-auto-start")

#: Long-lived daemons matching a finite prefix; waiting for them to die
#: would always burn the full timeout. Their appends are still caught
#: by the quiet-window condition while they are actively writing.
LONG_LIVED_THREAD_NAMES: frozenset[str] = frozenset({"workflow-scheduler"})


@dataclass
class QuiesceResult:
    ok: bool
    waited_seconds: float
    alive_writer_threads: list[str] = field(default_factory=list)
    inflight: int = 0
    attempted: int = 0

    def describe(self) -> str:
        return (
            f"audit writers not quiesced after {self.waited_seconds:.1f}s: "
            f"alive_writer_threads={self.alive_writer_threads} "
            f"inflight={self.inflight} attempted={self.attempted}"
        )


def _alive_writer_names(
    prefixes: Sequence[str],
    exclude_names: Iterable[str],
    enumerate_threads: Callable[[], Iterable[threading.Thread]],
) -> list[str]:
    excluded = set(exclude_names)
    current = threading.current_thread()
    return sorted(
        t.name
        for t in enumerate_threads()
        if t is not current
        and t.is_alive()
        and t.name not in excluded
        and any(t.name.startswith(prefix) for prefix in prefixes)
    )


def quiesce_audit_writers(
    *,
    timeout: float = 15.0,
    quiet_seconds: float = 0.25,
    prefixes: Sequence[str] = FINITE_WRITER_PREFIXES,
    exclude_names: Iterable[str] = LONG_LIVED_THREAD_NAMES,
    health_fn: Optional[Callable[[], dict]] = None,
    enumerate_threads: Callable[[], Iterable[threading.Thread]] = threading.enumerate,
    poll_seconds: float = 0.02,
) -> QuiesceResult:
    """Wait (bounded) until background audit writers are quiet.

    ``health_fn`` defaults to the real ``get_audit_write_health``; it is
    injectable so the helper itself is unit-testable without a store.
    """
    if health_fn is None:
        from src.kernels.audit import get_audit_write_health

        health_fn = get_audit_write_health

    started = time.monotonic()
    deadline = started + timeout
    quiet_since: Optional[float] = None
    quiet_attempted: Optional[int] = None
    alive: list[str] = []
    health: dict = {}

    while True:
        now = time.monotonic()
        alive = _alive_writer_names(prefixes, exclude_names, enumerate_threads)
        health = health_fn()
        inflight = int(health.get("inflight", 0))
        attempted = int(health.get("attempted", 0))

        if not alive and inflight == 0:
            if quiet_since is None or attempted != quiet_attempted:
                quiet_since = now
                quiet_attempted = attempted
            elif now - quiet_since >= quiet_seconds:
                return QuiesceResult(
                    ok=True,
                    waited_seconds=now - started,
                    alive_writer_threads=[],
                    inflight=inflight,
                    attempted=attempted,
                )
        else:
            quiet_since = None
            quiet_attempted = None

        if now >= deadline:
            return QuiesceResult(
                ok=False,
                waited_seconds=now - started,
                alive_writer_threads=alive,
                inflight=int(health.get("inflight", 0)),
                attempted=int(health.get("attempted", 0)),
            )
        time.sleep(min(poll_seconds, max(0.0, deadline - now)))
