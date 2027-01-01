"""Stoppable background-thread lifecycle sole authority (backend-five16/24).

DiskPressureMonitor and MemoryWatchdog copied the identical ``stop``
(set the stop event, join the worker thread with interval+1 timeout)
and the identical probe loop / thread spawn; PetFeed and
TrayStatePoller copied the identical start guard. One mixin; each
keeps its own stop timeout and start logging.

Single-instance (I/J v71): the old guard was check-then-act on a
shared stop event with no lock -- concurrent ``start()`` calls both
passed the alive check and ran two probe threads (peak 2 measured),
a probe hung past the stop join made the restart request vanish
(start saw the hung thread alive, returned, and nobody respawned
after it finally exited), and a fresh instance (gateway lifespan
rebuild, disk singleton replacement) started beside the hung old
one. Now: one lifecycle lock serialises spawn/stop decisions, each
generation gets its own stop event (a restart never clears the old
generation's event), a per-class registry makes the singleton hold
across instances, a start while the old generation is still
stopping is pending and respawns only on true exit, and ``stop()``
on the pending instance cancels it. Thread-start failure clears
the handle so a later start can retry.
"""

from __future__ import annotations

import contextlib
import logging
import threading
from typing import Callable, Optional

from src.common.interval_value import interval_seconds_or_default
from src.common.watch_value import judged_alive
from src.common.spawn_value import (
    judged_spawn_flag,
    judged_spawn_target,
    judged_thread_name,
)

_LIFECYCLE_LOCK = threading.RLock()
# type -> {"instance", "thread", "event", "pending"}; pending is
# (instance, name, target) awaiting the current generation's exit.
_REGISTRY: dict = {}


class StoppableThreadMixin:
    """持 ``_stop`` 事件 + ``_thread`` 的后台线程（探针另持 interval_s）。"""

    _stop: threading.Event
    _thread: Optional[threading.Thread]
    interval_s: float

    def check_once(self) -> str:  # pragma: no cover - 探针子类实现
        raise NotImplementedError

    def stop(self) -> None:
        """停探针线程（关停半段调用；最多等一个间隔）。

        挂死超过 join 上限时句柄保留、事件保持置位，后续 start
        只登记 pending、真退出才重起，绝不双跑；对 pending 的
        实例调 stop 取消其待重起。
        """
        thread = None
        with _LIFECYCLE_LOCK:
            state = _REGISTRY.get(type(self))
            if state is not None:
                pending = state.get("pending")
                if pending is not None and pending[0] is self:
                    state["pending"] = None
                if state.get("instance") is self:
                    event = state.get("event")
                    if isinstance(event, threading.Event):
                        event.set()
                    thread = state.get("thread")
            if thread is None:
                event = getattr(self, "_stop", None)
                if isinstance(event, threading.Event):
                    event.set()
                thread = getattr(self, "_thread", None)
        if judged_alive(thread) and thread is not threading.current_thread():
            thread.join(timeout=interval_seconds_or_default(
                getattr(self, "interval_s", None), 1.0, low=0.001) + 1)

    def _spawn_locked(self, name, target, clear_stop) -> bool:
        """Spawn decision + thread start; caller holds the lock."""
        state = _REGISTRY.get(type(self))
        if state is not None and judged_alive(state.get("thread")):
            event = state.get("event")
            if judged_spawn_flag(clear_stop) and isinstance(
                    event, threading.Event) and event.is_set():
                # Old generation still stopping (possibly hung in
                # check_once): accept as pending, respawn on exit.
                state["pending"] = (self, name, target)
                return True
            return False
        if judged_spawn_flag(clear_stop) or not isinstance(
                getattr(self, "_stop", None), threading.Event):
            event = threading.Event()
        else:
            event = self._stop
        self._stop = event

        def _run() -> None:
            try:
                target()
            finally:
                self._generation_exited(thread)

        thread = threading.Thread(target=_run, name=name, daemon=True)
        self._thread = thread
        _REGISTRY[type(self)] = {
            "instance": self, "thread": thread,
            "event": event, "pending": None,
        }
        try:
            thread.start()
        except BaseException:
            # Clear the handle so a later start can retry instead
            # of seeing a never-started thread as the singleton.
            if _REGISTRY.get(type(self), {}).get("thread") is thread:
                del _REGISTRY[type(self)]
            if getattr(self, "_thread", None) is thread:
                self._thread = None
            raise
        return True

    def _generation_exited(self, thread: threading.Thread) -> None:
        with _LIFECYCLE_LOCK:
            state = _REGISTRY.get(type(self))
            if state is None or state.get("thread") is not thread:
                return
            pending = state.get("pending")
            del _REGISTRY[type(self)]
            if pending is None:
                return
            instance, name, target = pending
            # Handle already cleared by _spawn_locked on failure;
            # the next explicit start() retries from a clean registry.
            with contextlib.suppress(Exception):
                instance._spawn_locked(name, target, True)

    def _spawn_thread(
        self, name: str, target: Callable[[], None], *, clear_stop: bool = False
    ) -> bool:
        """起 daemon 线程唯一判定（backend-five24）：已在跑不重复起。

        clear_stop 绑定停后可再起的重启语义（pet/tray 与探针
        disk/memory 同口径）：stop 置位后 start 不清事件，线程
        起了立刻退出、start 却报成功，是假运行（close-reopen2）。
        旧代还在停（探针挂死）时 start 登记 pending 并返回
        True（已受理），真退出才重起，绝不与旧代并跑。
        """
        judged_name = judged_thread_name(name)
        judged_target = judged_spawn_target(target)
        if judged_name is None or judged_target is None:
            return False
        with _LIFECYCLE_LOCK:
            return self._spawn_locked(
                judged_name, judged_target, clear_stop)

    def _probe_loop(self, failure_message: str, log: logging.Logger) -> None:
        """探针循环唯一判定：check_once 异常只记日志，永不杀网关。

        捕获本代事件：pending 重起换新事件后，旧代即使迟迟从
        check_once 返回也只看自己已置位的事件，立刻退出。
        """
        event = getattr(self, "_stop", None)
        while isinstance(event, threading.Event) and not event.is_set():
            try:
                self.check_once()
            except Exception:  # noqa: BLE001 - 探针永不杀网关
                log.warning(failure_message, exc_info=True)
            event.wait(interval_seconds_or_default(
                getattr(self, "interval_s", None), 1.0, low=0.001))

    def _start_probe(
        self, *, name: str, failure_message: str, log: logging.Logger
    ) -> bool:
        return self._spawn_thread(
            name, lambda: self._probe_loop(failure_message, log),
            clear_stop=True)
