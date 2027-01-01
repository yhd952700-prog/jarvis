"""Production checkpoint scheduler for the audit chain (C2 wiring).

WHY THIS EXISTS
---------------
``AuditStore.verify_incremental()`` and ``verify_rolling()`` are fully
implemented and unit-tested, but until now **nothing in production called
them**. Consequences that were observable from outside:

  * ``audit_verification_coverage()['checkpoint_count']`` stayed ``0`` forever;
  * ``/v1/ready`` therefore reported ``evidence_status="unverified"``
    permanently -- an honest gap that could never close on its own;
  * "verified" decayed into "we verified it once, on an unknown date".

This module is the missing producer. It is deliberately a **new, opt-in
module**: it does not edit the audit kernel, does not change the ``/verify``
endpoint (which stays read-only on purpose -- scanning a 300k-row chain per
request is not acceptable), and does not gate readiness.

DESIGN CONSTRAINTS
------------------
1. **Off by default.** A library must never silently start threads inside a
   consumer's process. Call :func:`start_background_verifier` explicitly.
2. **Daemon thread, one at a time.** A single daemon thread; a second call
   returns the existing worker instead of spawning a rival writer.
3. **Never raises into the host.** Verification problems are *observations*,
   not availability failures. Every failure is counted and exposed; the loop
   keeps running. (Mirrors CRIT-1C Layer 1: make the evidence layer observable
   without changing availability semantics.)
4. **Bounded work per tick.** Cost is proportional to the segment, not to
   history, so a tick cannot walk the whole chain.
5. **No fake green.** A failing segment is recorded as a failure with its
   ``failures`` detail; it is never reported as verified.

PERFORMANCE BUDGET (measured on this repo, temp DB, Python 3.12)
----------------------------------------------------------------
    verify_incremental(5000 events)  ~0.15 s   (~30 us/event)
    verify_rolling(5000 events)      ~0.15 s
Cost is flat in history size (the whole point of C2), so the budget is a
function of the *segment* size, not of the chain length. At the measured rate:

    5,000 events/tick  ~= 0.15 s   ~= 3% of a 5 s tick budget
   50,000 events/tick  ~= 1.5 s

Defaults below are sized from those numbers, with headroom for slower disks:
``segment=5000`` per incremental tick and a rolling pass every N ticks.

SCHEDULING FREQUENCY
--------------------
``incremental_interval_sec`` bounds how long the chain tail can stay
uncheckpointed; ``rolling_every_n_ticks`` bounds how long any already-checkpointed
region can go without being re-derived. Both are constructor arguments so a
deployment can trade CPU for evidence freshness explicitly and visibly.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, Optional

from src.common.checkpoint_value import (
    MAX_ROLLING_EVERY_N_TICKS, MAX_SEGMENT_EVENTS, checkpoint_id_present,
    clean_last_error, clean_status_counts, clean_tick_counter,
    clean_tick_dict, count_clean_zero, count_or_zero, estimate_seconds,
    failures_present, positive_int_or_none, rooted_flag,
    rolling_failure_label, status_or_failed, tick_error_label)
from src.common.duration_value import bounded_duration

from .structured_log import get_struct_logger

_log = get_struct_logger("jarvis.reliability.checkpointer")

# Measured on this repo; see module docstring. Exposed so operators and tests
# can reason about the budget instead of guessing.
US_PER_EVENT_VERIFY = 30.0
DEFAULT_SEGMENT_EVENTS = 5000
DEFAULT_INCREMENTAL_INTERVAL_SEC = 300.0
DEFAULT_ROLLING_EVERY_N_TICKS = 12  # => rolling pass ~every hour at 5 min ticks


def _rooted(cov: Dict[str, Any]) -> bool:
    # After retention pruning genesis-rooting is impossible by
    # policy; the honest claim is rooted at the retention floor.
    # Requiring genesis made every pruned store degraded forever
    # (false-red, residual-C probe).
    if not isinstance(cov, dict):
        return False
    return rooted_flag(dict.get(cov, "rooted_at_genesis")) \
        or rooted_flag(dict.get(cov, "rooted_at_retention_floor"))


def estimate_verify_seconds(events: int, us_per_event: float = US_PER_EVENT_VERIFY) -> float:
    """Predicted wall time to verify ``events`` events (budget helper)."""
    return estimate_seconds(events, us_per_event)


class CheckpointStats:
    """Observable counters for the background verifier."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.ticks = 0
        self.incremental_runs = 0
        self.rolling_runs = 0
        self.events_verified = 0
        self.events_reverified = 0
        self.checkpoints_written = 0
        self.segment_failures = 0
        self.tick_errors = 0
        self.last_tick_at: Optional[float] = None
        self.last_error: Optional[str] = None
        self.last_coverage: Optional[Dict[str, Any]] = None
        # Outcome of every tick. "It ran" is not evidence; the result is.
        self.last_status: Optional[str] = None
        self.status_counts: Dict[str, int] = {}

    def record_tick(self, coverage: Optional[Dict[str, Any]]) -> None:
        with self._lock:
            self.ticks = clean_tick_counter(self.ticks) + 1
            self.last_tick_at = time.time()
            if coverage is not None:
                self.last_coverage = clean_tick_dict(coverage)

    def record_incremental(self, result: Dict[str, Any]) -> None:
        if not isinstance(result, dict):
            result = {}
        with self._lock:
            self.incremental_runs = clean_tick_counter(
                self.incremental_runs) + 1
            self.events_verified = clean_tick_counter(
                self.events_verified) + count_or_zero(
                dict.get(result, "events_checked"))
            if checkpoint_id_present(
                    dict.get(result, "new_checkpoint_id")):
                self.checkpoints_written = clean_tick_counter(
                    self.checkpoints_written) + 1
            if dict.get(result, "segment_verified") is not True:
                self.segment_failures = clean_tick_counter(
                    self.segment_failures) + 1
                self.last_error = "incremental segment failed"

    def record_rolling(self, result: Dict[str, Any]) -> None:
        if not isinstance(result, dict):
            result = {}
        with self._lock:
            self.rolling_runs = clean_tick_counter(self.rolling_runs) + 1
            self.events_reverified = clean_tick_counter(
                self.events_reverified) + count_or_zero(
                dict.get(result, "events_reverified"))
            if failures_present(dict.get(result, "failures")):
                self.segment_failures = clean_tick_counter(
                    self.segment_failures) + 1
                self.last_error = rolling_failure_label(
                    dict.get(result, "failures"))

    def record_error(self, exc: BaseException) -> None:
        with self._lock:
            self.tick_errors = clean_tick_counter(self.tick_errors) + 1
            self.last_error = tick_error_label(exc)

    def record_status(self, status: str) -> None:
        """Record the tick's outcome so 'it ran' is never the only evidence.

        Also publishes it to the Prometheus gauge here, in the same function
        that stores it -- a writer and a publisher that compute separately
        eventually disagree, and then the dashboard and the readiness edge
        disagree about whether verification is working.
        """
        status = status_or_failed(status)
        with self._lock:
            self.last_status = status
            counts = clean_status_counts(self.status_counts)
            counts[status] = clean_tick_counter(counts.get(status)) + 1
            self.status_counts = counts
        try:
            from .audit_metrics import set_checkpointer_status

            set_checkpointer_status(status)
        except Exception:  # noqa: BLE001 - metrics must never break the verifier
            pass

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            last_tick_at = self.last_tick_at
            if type(last_tick_at) not in (int, float) or \
                    last_tick_at != last_tick_at or \
                    last_tick_at in (float("inf"), float("-inf")):
                last_tick_at = None
            return {
                "ticks": clean_tick_counter(self.ticks),
                "incremental_runs": clean_tick_counter(
                    self.incremental_runs),
                "rolling_runs": clean_tick_counter(self.rolling_runs),
                "events_verified": clean_tick_counter(
                    self.events_verified),
                "events_reverified": clean_tick_counter(
                    self.events_reverified),
                "checkpoints_written": clean_tick_counter(
                    self.checkpoints_written),
                "segment_failures": clean_tick_counter(
                    self.segment_failures),
                "tick_errors": clean_tick_counter(self.tick_errors),
                "last_tick_at": last_tick_at,
                "last_error": clean_last_error(self.last_error),
                "last_status": (
                    status_or_failed(self.last_status)
                    if self.last_status is not None else None),
                "status_counts": clean_status_counts(
                    self.status_counts),
                "last_coverage": (
                    clean_tick_dict(self.last_coverage)
                    if self.last_coverage is not None else None),
            }


class BackgroundVerifier:
    """Single daemon thread that keeps the chain checkpointed.

    The store is resolved lazily on every tick (callable) rather than captured,
    so a store created after the worker starts is still used, and a rebound
    ``AUDIT_DB_PATH`` is not silently pinned to a stale handle.
    """

    def __init__(
        self,
        store_factory: Callable[[], Any],
        *,
        segment_events: int = DEFAULT_SEGMENT_EVENTS,
        incremental_interval_sec: float = DEFAULT_INCREMENTAL_INTERVAL_SEC,
        rolling_every_n_ticks: int = DEFAULT_ROLLING_EVERY_N_TICKS,
        rolling_max_age_sec: Optional[float] = None,
        daemon: bool = False,
    ) -> None:
        if not callable(store_factory):
            raise ValueError("store_factory must be callable")
        self._store_factory = store_factory
        judged_segment = positive_int_or_none(
            segment_events, high=MAX_SEGMENT_EVENTS)
        if judged_segment is None:
            raise ValueError("segment_events invalid")
        self.segment_events = judged_segment
        interval = bounded_duration(
            incremental_interval_sec, low=0.001, high=86400.0)
        if interval is None:
            raise ValueError(
                'incremental_interval_sec must be finite and > 0')
        self.incremental_interval_sec = interval
        judged_max_age = None
        if rolling_max_age_sec is not None:
            judged_max_age = bounded_duration(
                rolling_max_age_sec, low=0.0)
            if judged_max_age is None:
                raise ValueError(
                    'rolling_max_age_sec must be finite and >= 0')
        judged_rolling = positive_int_or_none(
            rolling_every_n_ticks, high=MAX_ROLLING_EVERY_N_TICKS)
        if judged_rolling is None:
            raise ValueError("rolling_every_n_ticks invalid")
        self.rolling_every_n_ticks = judged_rolling
        self.rolling_max_age_sec = judged_max_age
        if type(daemon) is not bool:
            raise ValueError("daemon must be a true bool")
        # NON-DAEMON by default so a checkpoint write is never killed mid-flight
        # on interpreter exit. The obligation this creates is real: callers MUST
        # call stop() (the gateway lifespan does, in its shutdown half). The
        # wait is interruptible, so shutdown is prompt rather than blocking for
        # a full interval.
        self.daemon = daemon
        self.stats = CheckpointStats()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        # True once _run has decided to exit (under _lock), so a
        # concurrent start() cannot cancel the stop of a thread that
        # is already leaving and report a verifier that then dies.
        self._exiting = False

    # -- one pass ------------------------------------------------------- #
    def tick(self) -> Dict[str, Any]:
        """Run one incremental verify (+ rolling when due). Never raises.

        Always records an outcome in ``out["status"]`` -- ``ok`` /
        ``degraded`` / ``failed``. A scheduler that only logs "I ran" is the
        same disease as a gate that cannot fail: it produces the appearance of
        evidence without the substance.
        """
        out: Dict[str, Any] = {"rolling": None, "incremental": None, "status": None}
        recorded = False
        try:
            if not callable(self._store_factory):
                raise ValueError("store_factory must be callable")
            store = self._store_factory()
            segment = positive_int_or_none(
                self.segment_events, high=MAX_SEGMENT_EVENTS) \
                or DEFAULT_SEGMENT_EVENTS

            inc = store.verify_incremental(max_events=segment)
            self.stats.record_incremental(inc)
            out["incremental"] = clean_tick_dict(inc)

            # Cadence: run rolling on every Nth COMPLETED tick. Two guards:
            #  - `every == 1` means "every tick, including the first";
            #  - otherwise skip tick 1, because `0 % N == 0` is True in Python
            #    and would fire rolling immediately at startup.
            completed = self.stats.snapshot()["ticks"]
            every = positive_int_or_none(
                self.rolling_every_n_ticks,
                high=MAX_ROLLING_EVERY_N_TICKS) \
                or DEFAULT_ROLLING_EVERY_N_TICKS
            due = (every == 1) or (completed > 0 and completed % every == 0)
            rol = None
            if due:
                max_age = None
                if self.rolling_max_age_sec is not None:
                    max_age = bounded_duration(
                        self.rolling_max_age_sec, low=0.0)
                rol = store.verify_rolling(
                    budget_events=segment,
                    max_age_sec=max_age,
                )
                self.stats.record_rolling(rol)
                out["rolling"] = clean_tick_dict(rol)
                rol_clean = out["rolling"]
                _log.info(
                    "rolling_pass_complete",
                    events_reverified=rol_clean.get("events_reverified"),
                    failures=(
                        len(rol_clean["failures"])
                        if type(rol_clean.get("failures")) is list
                        else 1 if failures_present(
                            dict.get(rol, "failures")
                            if isinstance(rol, dict) else None)
                        else 0),
                    remaining_stale=rol_clean.get("remaining_stale"),
                )

            cov = store.verification_coverage()
            self.stats.record_tick(cov)
            cov_clean = clean_tick_dict(cov)

            # Outcome, not just liveness:
            #   failed   -- a segment did not re-derive, or the tick errored
            #   degraded -- it ran and wrote, but coverage is still behind
            #               (uncovered events or not rooted at genesis)
            #   ok       -- the covered range is complete and genesis-rooted
            rolling_failed = due and (
                not isinstance(rol, dict)
                or failures_present(dict.get(rol, "failures")))
            if not isinstance(inc, dict) \
                    or dict.get(inc, "segment_verified") is not True \
                    or rolling_failed:
                status = "failed"
            elif not isinstance(cov, dict) \
                    or not count_clean_zero(
                        dict.get(cov, "uncovered_events")) \
                    or not count_clean_zero(
                        dict.get(cov, "invalid_checkpoint_count")) \
                    or not _rooted(cov):
                status = "degraded"
            else:
                status = "ok"
            out["status"] = status
            _log.info(
                "checkpoint_tick_complete",
                status=status,
                checkpoints=cov_clean.get("checkpoint_count"),
                uncovered=cov_clean.get("uncovered_events"),
                coverage_ratio=cov_clean.get("coverage_ratio"),
                rooted_at_genesis=cov_clean.get("rooted_at_genesis"),
            )
            self.stats.record_status(status)
            recorded = True
        except Exception as exc:  # never propagate into the host process
            self.stats.record_error(exc)
            if not recorded:
                self.stats.record_status("failed")
            out["status"] = "failed"
            _log.error(
                "checkpoint_tick_failed", error=tick_error_label(exc))
        return out

    def _run(self) -> None:
        while True:
            if self._stop.is_set():
                with self._lock:
                    self._exiting = True
                return
            self.tick()
            interval = bounded_duration(
                self.incremental_interval_sec, low=0.001, high=86400.0)
            self._stop.wait(
                interval or DEFAULT_INCREMENTAL_INTERVAL_SEC)

    # -- lifecycle ------------------------------------------------------ #
    def start(self) -> bool:
        """Start the daemon thread. Returns False if already running.

        Restart while a previous tick is still hung (stop timed out)
        must never spawn a second verifier ticking the same store
        (I/J v60 probe: concurrent tick peak 2). If the old thread
        is alive and not yet exiting, cancelling its pending stop
        keeps exactly that one verifier running; if it is already
        exiting, wait for it outside the lock, then start fresh.
        """
        while True:
            with self._lock:
                t = self._thread
                if t is not None and t.is_alive():
                    if not self._exiting:
                        self._stop.clear()
                        return False
                else:
                    # stop() 置位的事件必须清掉，否则重起的线程立刻
                    # 退出、start 却报成功（假运行，close-reopen2）。
                    self._stop.clear()
                    self._exiting = False
                    t = threading.Thread(
                        target=self._run,
                        name="jarvis-audit-checkpointer",
                        daemon=self.daemon,
                    )
                    self._thread = t
                    t.start()
                    break
            t.join()
        _log.info(
            "background_verifier_started",
            segment_events=self.segment_events,
            incremental_interval_sec=self.incremental_interval_sec,
            rolling_every_n_ticks=self.rolling_every_n_ticks,
            predicted_seconds_per_tick=round(
                estimate_verify_seconds(self.segment_events), 4
            ),
        )
        return True

    def stop(self, timeout: float = 5.0) -> None:
        judged = bounded_duration(timeout, low=0.0, high=3600.0)
        timeout = 5.0 if judged is None else judged
        self._stop.set()
        t = self._thread
        if t is not None:
            t.join(timeout=timeout)
        with self._lock:
            # Only forget the thread once it is truly dead. Clearing
            # the handle of a hung tick made running=False and let a
            # restart spawn a second verifier (I/J v60).
            if self._thread is not None and not self._thread.is_alive():
                self._thread = None
                self._exiting = False
        _log.info("background_verifier_stopped", stats=self.stats.snapshot())

    @property
    def running(self) -> bool:
        t = self._thread
        return t is not None and t.is_alive()


_worker: Optional[BackgroundVerifier] = None
_worker_lock = threading.Lock()


def start_background_verifier(
    store_factory: Optional[Callable[[], Any]] = None,
    **kwargs: Any,
) -> BackgroundVerifier:
    """Start (or return) the process-wide background verifier.

    ``store_factory`` defaults to the audit kernel's ``get_audit_store``.
    Idempotent: a second call returns the already-running worker instead of
    starting a rival thread (two threads writing checkpoints would be exactly
    the kind of concurrency bug this project exists to prevent).
    """
    global _worker
    if store_factory is None:
        from src.kernels.audit import get_audit_store

        store_factory = get_audit_store

    with _worker_lock:
        if _worker is not None and _worker.running:
            # Cancel a pending stop of the one live verifier instead
            # of spawning a rival (restart-after-hung-stop, v60).
            _worker.start()
            return _worker
        _worker = BackgroundVerifier(store_factory, **kwargs)
        _worker.start()
        return _worker


def get_background_verifier() -> Optional[BackgroundVerifier]:
    return _worker


def get_checkpointer_status() -> Dict[str, Any]:
    """Readiness-consumable view of the checkpointer's tick outcomes.

    This exists because the outcome was computed and then dropped: a
    checkpointer that reported ``failed`` on every tick was indistinguishable
    from one reporting ``ok`` at every operator-visible surface. Consumers
    (:mod:`src.gateway.health`) use this rather than reaching into the worker.

    ``available`` is False when no verifier is running in this process, and
    ``last_status`` is None when it has never ticked. Both are reported as
    healthy: a deployment that does not run the background verifier is a
    configuration state, not a failure, and must not be taken out of rotation.
    """
    worker = get_background_verifier()
    if worker is None:
        return {
            "available": False,
            "last_status": None,
            "status_counts": {},
            "ticks": 0,
            "last_error": None,
        }
    snap = worker.stats.snapshot()
    return {
        "available": True,
        "last_status": snap.get("last_status"),
        "status_counts": dict(snap.get("status_counts") or {}),
        "ticks": snap.get("ticks", 0),
        "last_error": snap.get("last_error"),
    }


def stop_background_verifier(timeout: float = 5.0) -> None:
    global _worker
    with _worker_lock:
        if _worker is not None:
            _worker.stop(timeout=timeout)
            # Keep the handle while its tick is still hung: dropping
            # it would let the next start create a second verifier.
            if not _worker.running:
                _worker = None
