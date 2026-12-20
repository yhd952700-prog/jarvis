"""Stoppable background-thread lifecycle sole authority (backend-five16).

DiskPressureMonitor and MemoryWatchdog copied the identical ``stop``
(set the stop event, join the worker thread with interval+1 timeout).
One mixin; both keep their own start/loop logic.
"""

from __future__ import annotations

import threading
from typing import Optional


class StoppableThreadMixin:
    """持 ``_stop`` 事件 + ``_thread`` + ``interval_s`` 的后台探针。"""

    _stop: threading.Event
    _thread: Optional[threading.Thread]
    interval_s: float

    def stop(self) -> None:
        """停探针线程（关停半段调用；最多等一个间隔）。"""
        self._stop.set()
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=self.interval_s + 1)
