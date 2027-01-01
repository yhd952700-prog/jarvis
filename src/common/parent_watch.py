"""父进程看护：启动器/托盘的父进程没了，网关也要跟着退。

为什么需要它
------------
抖音式"双击快捷方式"的真实退出方式是：用户直接关掉控制台窗口，或任务管理器
结束启动器。Windows 不会因为父进程死亡而杀掉子进程 —— 网关会变成孤儿，
继续占着端口、继续持有单实例锁。用户再双击时只会看到"已经在运行（pid=…）"，
却找不到那个窗口去关它。

父进程在拉起网关时把自己的 pid 传进来（``JARVIS_PARENT_PID``）；这里用
``psutil`` 等待父进程退出，一旦退出就请求 uvicorn 优雅停机。没有父进程信息
时（手动 ``python -m src.gateway``、测试、系统服务）什么都不做。

同一 pid 只起一条看护线程（I/J v74）：此前每次调用都新起线程
（探针同 pid 20 次 = 20 条线程全在轮询、父死时回调重复触发），
重复调用改为把回调挂到既有看护上；看护的 pid 数与每 pid 回调数
都有上限，满了返回 ``None`` 诚实拒绝，不再无界堆线程。
"""

from __future__ import annotations

import os
import threading
from typing import Any, Callable

from src.common.interval_value import interval_seconds_or_default
from src.common.watch_value import judged_parent_pid, judged_pid_text

PARENT_PID_ENV = "JARVIS_PARENT_PID"

_registry_lock = threading.Lock()
# pid -> {"thread": Thread, "stops": [callable, ...]}
_registry: dict[int, dict[str, Any]] = {}


def _max_watches() -> int:
    raw = (os.environ.get("JARVIS_PARENT_WATCH_MAX") or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(256, value))


def watch_parent(
    server: Any,
    *,
    parent_pid: int | None = None,
    interval: float = 2.0,
    on_exit: Callable[[], None] | None = None,
) -> threading.Thread | None:
    """在后台线程里等父进程退出，然后让 ``server`` 优雅停机。

    返回线程（便于测试等待）；没有可看护的父进程、或看护名额
    已满时返回 ``None``。同 pid 重复调用返回既有线程，回调
    挂到同一看护上，父死时各触发一次。
    """
    interval = interval_seconds_or_default(interval, 2.0, low=0.05)
    pid = judged_parent_pid(parent_pid)
    if pid is None and parent_pid is None:
        pid = judged_pid_text(os.environ.get(PARENT_PID_ENV) or "")
    if pid is None or pid == os.getpid():
        return None

    def _stop() -> None:
        if callable(on_exit):
            try:
                on_exit()
                return
            except Exception:  # noqa: BLE001 - 回调失败仍须停机
                pass
        try:
            server.should_exit = True
        except Exception:  # noqa: BLE001 - 无 server 不拖死看护线程
            pass

    entry: dict[str, Any] = {"thread": None, "stops": [_stop]}

    def _run() -> None:
        try:
            try:
                import psutil
            except ImportError:
                # 精简运行时：退化为「不处理」，绝不反向拖死网关
                return
            try:
                parent = psutil.Process(pid)
            except (psutil.Error, ValueError, TypeError, OverflowError):
                pass
            else:
                while True:
                    try:
                        if parent.wait(timeout=interval) is not None:
                            break
                    except psutil.TimeoutExpired:
                        continue
                    except psutil.Error:
                        break
            with _registry_lock:
                stops = list(entry["stops"])
                if _registry.get(pid) is entry:
                    del _registry[pid]
            for stop in stops:
                stop()
        finally:
            with _registry_lock:
                if _registry.get(pid) is entry:
                    del _registry[pid]

    thread = threading.Thread(target=_run, name="jarvis-parent-watch", daemon=True)
    entry["thread"] = thread
    with _registry_lock:
        existing = _registry.get(pid)
        if existing is not None and existing["thread"].is_alive():
            if len(existing["stops"]) >= _max_watches():
                return None
            existing["stops"].append(_stop)
            return existing["thread"]
        if existing is None and len(_registry) >= _max_watches():
            return None
        _registry[pid] = entry
    try:
        thread.start()
    except Exception:  # noqa: BLE001 - 起不来就回滚名额，调用方重试
        with _registry_lock:
            if _registry.get(pid) is entry:
                del _registry[pid]
        return None
    return thread


__all__ = ["PARENT_PID_ENV", "watch_parent"]
