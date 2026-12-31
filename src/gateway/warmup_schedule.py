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

H片F 续（Windows run 50901734834）：三件事落地后 L04 过、L06 仍
HTTP 0 约 2.3 分钟——单条重导入链的步内长导入本身就够饿死事件
循环，步间 0.3s 让出救不回步内。预热是纯优化，启动必须整体推迟
到首屏之后的空闲窗（``wait_for_idle_window``：最短推迟 + 请求
静默，最长推迟封顶），步与步之间再查请求活跃（``before_step``
门），冷装后前两分钟请求不与任何重导入抢 GIL/导入锁。
"""

from __future__ import annotations

import math
import sys
import threading
import time
from typing import Callable, Iterable, Optional, Tuple

from src.common.clock_value import monotonic_or_none, monotonic_reading
from src.common.duration_value import clamped_duration
from src.common.scheduler_value import enabled_flag
from src.common.startup_value import clean_text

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


class RequestActivity:
    """最近一次真实请求的时间戳（探针不计，由调用方过滤）。

    预热推迟判定只读它：请求刚来过就说明用户正在用，预热继续等。
    线程安全；只写内存时间戳，开销可忽略。
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last: Optional[float] = None

    def note(self, now: Optional[float] = None) -> None:
        judged = monotonic_reading(time.monotonic) if now is None \
            else monotonic_or_none(now)
        if judged is None:
            return  # garbage stamp never poisons quiet judgement
        with self._lock:
            self._last = judged

    def quiet_seconds(self, now: Optional[float] = None) -> float:
        """距最近一次请求多少秒；从未有请求返回 inf（天然静默）。"""
        with self._lock:
            last = self._last
        if last is None:
            return math.inf
        if now is None:
            current = monotonic_reading(time.monotonic)
        else:
            judged = monotonic_or_none(now)
            if judged is None:
                return 0.0  # garbage now: never claim quiet
            current = judged
        return max(0.0, current - last)


_ACTIVITY = RequestActivity()


def get_request_activity() -> RequestActivity:
    """进程级单例：中间件打点，预热线程读静默时长。"""
    return _ACTIVITY


def wait_for_idle_window(
    activity: RequestActivity,
    *,
    min_delay_seconds: float,
    quiet_seconds: float,
    max_defer_seconds: float,
    stop_event: threading.Event,
    poll_seconds: float = 0.25,
    clock: Callable[[], float] = time.monotonic,
    sleep: Optional[Callable[[float], None]] = None,
) -> str:
    """等到空闲窗才放行预热启动，返回放行原因。

    放行条件（``"idle"``）：已等满 ``min_delay_seconds`` 且最近
    ``quiet_seconds`` 内没有真实请求——冷装后前两分钟请求不与重
    导入抢 GIL。持续有请求时最长推迟 ``max_defer_seconds`` 封顶
    （``"max_defer"``，<=0 表示不封顶），预热不能被流量无限饿死；
    封顶优先于最短推迟（max < min 时到 max 即放行）。关停立刻
    放行返回 ``"stopped"``，调用方据此放弃预热。
    """
    if not callable(getattr(stop_event, "is_set", None)) or \
            not callable(getattr(activity, "quiet_seconds", None)):
        return "stopped"
    if sleep is None or not callable(sleep):
        # 默认睡在关停事件上：关停即醒，不拖 lifespan 收尾。
        sleep = getattr(stop_event, "wait", None)
        if not callable(sleep):
            return "stopped"
    # Garbage durations/clock must never loop forever: judged
    # defaults, garbage clock falls back to real monotonic.
    min_delay_seconds = clamped_duration(
        min_delay_seconds, default=0.0, low=0.0, high=86400.0)
    quiet_seconds = clamped_duration(
        quiet_seconds, default=0.0, low=0.0, high=86400.0)
    max_defer_seconds = clamped_duration(
        max_defer_seconds, default=0.0, low=0.0, high=86400.0)
    poll_seconds = clamped_duration(
        poll_seconds, default=0.25, low=0.001, high=60.0)
    start = monotonic_reading(clock)
    while True:
        if stop_event.is_set():
            return "stopped"
        now = monotonic_reading(clock)
        elapsed = now - start
        quiet = activity.quiet_seconds(now=now)
        if elapsed >= min_delay_seconds and quiet >= quiet_seconds:
            return "idle"
        if max_defer_seconds > 0 and elapsed >= max_defer_seconds:
            return "max_defer"
        # 睡到下一个可能放行的时刻为止（封顶 poll，保证关停/新请求
        # 被及时看见；假时钟测试靠 sleep 推进时间）。
        waits = [poll_seconds]
        if elapsed < min_delay_seconds:
            waits.append(min_delay_seconds - elapsed)
        if quiet < quiet_seconds:
            waits.append(quiet_seconds - quiet)
        if max_defer_seconds > 0 and elapsed < max_defer_seconds:
            waits.append(max_defer_seconds - elapsed)
        sleep(max(0.001, min(waits)))


def run_steps_with_yield(
    steps: Iterable[Step],
    *,
    yield_seconds: float,
    stop_event: threading.Event,
    run_step: Callable[[str, Callable[[], None]], None],
    sleep: Callable[[float], None] = time.sleep,
    before_step: Optional[Callable[[str], bool]] = None,
) -> int:
    """逐个跑预热步，步与步之间让出 ``yield_seconds``。

    关停检查在每步开始前做（与旧行为一致：关停后不再首触存储单例）；
    让出只发生在两步之间，首步前与末步后不白等。``before_step`` 是
    步前活跃门（H片F）：每步开跑前调用，返回 False 即停手——预热
    进行中用户开始活跃时，剩余步等空闲窗再说，不与请求抢导入锁。
    返回实际跑完的步数；中途停手返回已跑步数，调用方据此决定要不
    要报 finished。
    """
    yield_seconds = clamped_duration(
        yield_seconds, default=0.0, low=0.0, high=60.0)
    if not callable(sleep):
        sleep = time.sleep
    if not callable(run_step) or \
            not callable(getattr(stop_event, "is_set", None)):
        return 0
    if before_step is not None and not callable(before_step):
        return 0
    if isinstance(steps, (str, bytes, dict)) or steps is None:
        return 0
    try:
        raw_steps = list(steps)[:1000]
    except TypeError:
        return 0
    step_list = []
    for item in raw_steps:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            continue
        # Step names are display text, not identity keys:
        # label judgement NFKC-folded fullwidth parentheses
        # in the Chinese step names, breaking the reported
        # names.  Bounded single-line clean text preserves.
        name = clean_text(item[0], max_len=256) or ""
        if not name or not callable(item[1]):
            continue
        step_list.append((name, item[1]))
    completed = 0
    for index, (name, action) in enumerate(step_list):
        if stop_event.is_set():
            return completed
        if index > 0 and yield_seconds > 0:
            sleep(yield_seconds)
            if stop_event.is_set():
                return completed
        if before_step is not None and \
                not enabled_flag(before_step(name)):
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
    if not callable(getattr(thread, "is_alive", None)) or \
            not callable(getattr(thread, "join", None)):
        return True
    if not callable(getattr(stop_event, "is_set", None)):
        return False
    timeout_seconds = clamped_duration(
        timeout_seconds, default=0.0, low=0.0, high=86400.0)
    poll_seconds = clamped_duration(
        poll_seconds, default=0.2, low=0.001, high=60.0)
    deadline = time.monotonic() + timeout_seconds
    while thread.is_alive():
        if stop_event.is_set():
            return False
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        thread.join(min(poll_seconds, remaining))
    return True
