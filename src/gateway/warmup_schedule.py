"""后台预热排程：让预热永远饿不死首屏之后的请求。

Windows Installer CI 实证（run 50895214145）：首屏（L03）发出去后，
对话链预热线程立刻连跑五步重导入（OpenTelemetry / prometheus /
名册 / LLM provider / 自检），本地排程器线程又在 8s 后并行导入自己
的链——两条重导入链同时抢 GIL 与导入锁，慢盘/杀软扫描下 L04/L06
连续 16 次重试全 HTTP 0、饿了 5 分钟以上，L07 预热跑完才恢复。

修法不是加长重试窗，而是产品侧三件事：
1. 串行化：排程器导入等预热线程收尾再开始，同一时刻只有一条
   重导入链在跑（``wait_for_thread``）。
2. 步间让出：预热每步之间 sleep 一小段，把 GIL 与 CPU 让回事件
   循环排空积压请求（``run_steps_with_yield``）。
3. 低优先级：预热/排程器线程在 Windows 上降为 BELOW_NORMAL，
   请求线程永远先拿到 CPU（``lower_current_thread_priority``）。
"""

from __future__ import annotations

import sys
import threading
import time
from typing import Callable, Iterable, Optional, Tuple

Step = Tuple[str, Callable[[], None]]


def lower_current_thread_priority() -> bool:
    """把当前线程降为低于正常优先级（仅 Windows 有 per-thread 优先级）。

    POSIX 没有可移植的 per-thread nice（os.nice 是进程级的，会连请求
    线程一起降），直接返回 False 不动。失败只返回 False，绝不抛——
    优先级是优化，不是正确性条件。
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        # THREAD_PRIORITY_BELOW_NORMAL = -1；GetCurrentThread 返回伪句柄。
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        return bool(kernel32.SetThreadPriority(kernel32.GetCurrentThread(), -1))
    except Exception:  # noqa: BLE001 - 优化失败不能拖垮后台线程
        return False


def run_steps_with_yield(
    steps: Iterable[Step],
    *,
    yield_seconds: float,
    stop_event: threading.Event,
    run_step: Callable[[str, Callable[[], None]], None],
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """逐个跑预热步，步与步之间让出 ``yield_seconds``。

    关停检查在每步开始前做（与旧行为一致：关停后不再首触存储单例）；
    让出只发生在两步之间，首步前与末步后不白等。返回实际跑完的步数；
    中途关停返回已跑步数，调用方据此决定要不要报 finished。
    """
    step_list = list(steps)
    completed = 0
    for index, (name, action) in enumerate(step_list):
        if stop_event.is_set():
            return completed
        if index > 0 and yield_seconds > 0:
            sleep(yield_seconds)
            if stop_event.is_set():
                return completed
        run_step(name, action)
        completed += 1
    return completed


def wait_for_thread(
    thread: Optional[threading.Thread],
    *,
    stop_event: threading.Event,
    timeout_seconds: float,
    poll_seconds: float = 0.2,
) -> bool:
    """等另一条后台导入链收尾（串行化），关停或超时即放行。

    返回 True 表示对方已结束（或本就没有对方）；False 表示超时/关停
    提前放行——串行化是防饿死优化，对方卡死时不能把自己也拖死。
    """
    if thread is None or thread is threading.current_thread():
        return True
    deadline = time.monotonic() + max(0.0, timeout_seconds)
    while thread.is_alive():
        if stop_event.is_set():
            return False
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        thread.join(min(poll_seconds, remaining))
    return True
