"""Adaptive-delay scheduler, code-level ported for Jarvis.

Provenance
----------
Upstream project : OpenMausBot (milind-soni/OpenMausBot) @ a6a2b8b
Upstream path    : src/lib/adaptive-poll.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported. The upstream
                   enterprise/ directory was never checked out, read,
                   or copied.)
Copyright header : none in the source file; covered by the repository
                   root LICENSE (Apache-2.0), NOTICE (Copyright 2026
                   Milind Soni and OpenMausBot contributors), and
                   LICENSING.md (enterprise/ carve-out, excluded).
                   The root NOTICE does not mention this file.
License          : Apache-2.0; full text bundled verbatim as
                   LICENSE.txt and upstream NOTICE as NOTICE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Port type: code-level rewrite TypeScript -> Python. Semantics carried
over item by item: schedule() first clears any pending timer, is a
no-op after cancel(), computes the delay at schedule time clamped to
>= 0, and the fired callback clears its own handle before running
only if not cancelled; cancel() is terminal and idempotent.
Modified for Jarvis: feature flag (default ON since wiring into the
preview idle watchdog, src/ai/preview_server.py; explicit
0/false/no/off disables and restores the legacy fixed-interval loop),
injectable timer
factory (default threading.Timer) so tests never sleep, Python
naming/typing.

Wired into the preview-server idle watchdog polling path
(feature/openmaus-wire).
"""

from __future__ import annotations

from src.common.env_parse import env_flag
from src.common.poll_value import judged_poll_delay_ms
import threading
from collections.abc import Callable
from typing import Protocol

ENABLED_ENV = "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED"


class OpenMausBotAdaptivePollDisabled(RuntimeError):
    """Raised when the adaptive-poll port is used while flag is off."""


def adaptive_poll_enabled() -> bool:
    # Wired into a real Jarvis path (feature/openmaus-wire): default ON;
    # only an explicit 0/false/no/off disables (rollback switch).
    return env_flag(ENABLED_ENV)


def _require_enabled() -> None:
    if not adaptive_poll_enabled():
        raise OpenMausBotAdaptivePollDisabled(
            f"OpenMausBot adaptive-poll port is disabled "
            f"(unset {ENABLED_ENV} or set it to 1 to enable)"
        )


class TimerHandle(Protocol):
    def cancel(self) -> None:
        ...


TimerFactory = Callable[[float, Callable[[], None]], TimerHandle]


def _threading_timer(delay_ms: float, callback: Callable[[], None]) -> TimerHandle:
    timer = threading.Timer(delay_ms / 1000.0, callback)
    timer.daemon = True
    timer.start()
    return timer


class AdaptiveScheduler:
    """Schedules repeated callbacks with an adaptive delay computed at
    schedule time, avoiding fixed 1-second polling loops when the
    active interval is much longer. (Upstream doc comment, retained.)
    """

    def __init__(
        self,
        get_delay_ms: Callable[[], float],
        run: Callable[[], None],
        *,
        timer_factory: TimerFactory | None = None,
    ) -> None:
        _require_enabled()
        # Poll judgement (poll-check): non-callable delay/run/factory
        # refuse at construction instead of crashing the timer thread
        # or faking a pending schedule that never fires.
        if not callable(get_delay_ms) or not callable(run) or (
                timer_factory is not None and not callable(timer_factory)):
            raise TypeError("adaptive poll callbacks must be callable")
        self._get_delay_ms = get_delay_ms
        self._run = run
        self._timer_factory = timer_factory or _threading_timer
        self._timer: TimerHandle | None = None
        self._cancelled = False
        # 单例守卫（v69）：并发 schedule()/tick 自续曾各留一个待发
        # timer，两条链永久并行 tick。锁串行化 + 代际号作废旧 timer
        # 的迟到触发（cancel 只挡未触发者，竞态下已进 _fire 的靠
        # 代际号识别）。
        self._lock = threading.RLock()
        self._generation = 0

    def _clear_locked(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def schedule(self) -> None:
        with self._lock:
            self._clear_locked()
            if self._cancelled:
                return
            self._generation += 1
            generation = self._generation

            def _fire() -> None:
                with self._lock:
                    if self._cancelled or generation != self._generation:
                        return
                    self._timer = None
                self._run()

            # NaN delay used to read 0 (busy loop), inf/huge never woke,
            # containers crashed float(): judged, garbage reads 30s.
            handle = self._timer_factory(
                judged_poll_delay_ms(self._get_delay_ms()), _fire)
            if not callable(getattr(handle, "cancel", None)):
                raise TypeError("adaptive poll timer handle must cancel")
            if generation == self._generation and not self._cancelled:
                self._timer = handle
            else:  # factory 内重入 schedule/cancel：本代已作废
                handle.cancel()

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            self._generation += 1
            self._clear_locked()

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    @property
    def pending(self) -> bool:
        return self._timer is not None


def create_adaptive_scheduler(
    get_delay_ms: Callable[[], float],
    run: Callable[[], None],
    *,
    timer_factory: TimerFactory | None = None,
) -> AdaptiveScheduler:
    return AdaptiveScheduler(get_delay_ms, run, timer_factory=timer_factory)
