"""Stoppable background-thread lifecycle sole authority (backend-five16/24).

DiskPressureMonitor and MemoryWatchdog copied the identical ``stop``
(set the stop event, join the worker thread with interval+1 timeout)
and the identical probe loop / thread spawn; PetFeed and
TrayStatePoller copied the identical start guard. One mixin; each
keeps its own stop timeout and start logging.
"""

from __future__ import annotations

import logging
import threading
from typing import Callable, Optional

from src.common.interval_value import interval_seconds_or_default
from src.common.spawn_value import (
    judged_spawn_flag,
    judged_spawn_target,
    judged_thread_name,
)


class StoppableThreadMixin:
    """持 ``_stop`` 事件 + ``_thread`` 的后台线程（探针另持 interval_s）。"""

    _stop: threading.Event
    _thread: Optional[threading.Thread]
    interval_s: float

    def check_once(self) -> str:  # pragma: no cover - 探针子类实现
        raise NotImplementedError

    def stop(self) -> None:
        """停探针线程（关停半段调用；最多等一个间隔）。"""
        if isinstance(self._stop, threading.Event):
            self._stop.set()
        thread = self._thread
        if isinstance(thread, threading.Thread) and thread.is_alive():
            thread.join(timeout=interval_seconds_or_default(
                getattr(self, "interval_s", None), 1.0, low=0.001) + 1)

    def _spawn_thread(
        self, name: str, target: Callable[[], None], *, clear_stop: bool = False
    ) -> bool:
        """起 daemon 线程唯一判定（backend-five24）：已在跑不重复起。

        clear_stop 绑定停后可再起的重启语义（pet/tray 与探针
        disk/memory 同口径）：stop 置位后 start 不清事件，线程
        起了立刻退出、start 却报成功，是假运行（close-reopen2）。
        """
        judged_name = judged_thread_name(name)
        judged_target = judged_spawn_target(target)
        if judged_name is None or judged_target is None:
            return False
        if isinstance(self._thread, threading.Thread) \
                and self._thread.is_alive():
            return False
        if not isinstance(self._stop, threading.Event):
            self._stop = threading.Event()
        if judged_spawn_flag(clear_stop):
            self._stop.clear()
        self._thread = threading.Thread(
            target=judged_target, name=judged_name, daemon=True)
        self._thread.start()
        return True

    def _probe_loop(self, failure_message: str, log: logging.Logger) -> None:
        """探针循环唯一判定：check_once 异常只记日志，永不杀网关。"""
        while isinstance(self._stop, threading.Event) \
                and not self._stop.is_set():
            try:
                self.check_once()
            except Exception:  # noqa: BLE001 - 探针永不杀网关
                log.warning(failure_message, exc_info=True)
            self._stop.wait(interval_seconds_or_default(
                getattr(self, "interval_s", None), 1.0, low=0.001))

    def _start_probe(
        self, *, name: str, failure_message: str, log: logging.Logger
    ) -> bool:
        return self._spawn_thread(
            name, lambda: self._probe_loop(failure_message, log),
            clear_stop=True)
