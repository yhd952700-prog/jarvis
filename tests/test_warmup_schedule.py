"""预热排程防饿死（Windows CI run 50895214145）。

首屏后预热五步重导入连跑 + 排程器并行导入，L04/L06 饿 5 分钟全
HTTP 0。契约：步间让出、重导入链串行、后台线程低优先级（Windows）。
"""

import threading
import time

from src.gateway.warmup_schedule import (
    lower_current_thread_priority,
    run_steps_with_yield,
    wait_for_thread,
)


def test_steps_yield_between_not_before_first_or_after_last():
    events = []
    steps = [(name, (lambda n=name: events.append(("run", n))))
             for name in ("a", "b", "c")]
    completed = run_steps_with_yield(
        steps,
        yield_seconds=0.3,
        stop_event=threading.Event(),
        run_step=lambda name, action: action(),
        sleep=lambda s: events.append(("sleep", s)),
    )
    assert completed == 3
    assert events == [
        ("run", "a"), ("sleep", 0.3),
        ("run", "b"), ("sleep", 0.3),
        ("run", "c"),
    ]


def test_steps_stop_before_next_step_on_shutdown():
    stop = threading.Event()
    ran = []

    def run_step(name, action):
        ran.append(name)
        stop.set()

    completed = run_steps_with_yield(
        [("a", lambda: None), ("b", lambda: None)],
        yield_seconds=0,
        stop_event=stop,
        run_step=run_step,
        sleep=lambda s: None,
    )
    assert completed == 1
    assert ran == ["a"]


def test_wait_for_thread_serializes_until_warmup_done():
    order = []

    def warmup():
        time.sleep(0.15)
        order.append("warmup-done")

    thread = threading.Thread(target=warmup)
    thread.start()
    assert wait_for_thread(
        thread, stop_event=threading.Event(), timeout_seconds=5
    ) is True
    order.append("scheduler-start")
    assert order == ["warmup-done", "scheduler-start"]


def test_wait_for_thread_timeout_releases():
    thread = threading.Thread(target=lambda: time.sleep(2), daemon=True)
    thread.start()
    started = time.monotonic()
    assert wait_for_thread(
        thread, stop_event=threading.Event(), timeout_seconds=0.1
    ) is False
    assert time.monotonic() - started < 1.0


def test_wait_for_thread_none_and_self_are_noops():
    assert wait_for_thread(
        None, stop_event=threading.Event(), timeout_seconds=0
    ) is True
    assert wait_for_thread(
        threading.current_thread(),
        stop_event=threading.Event(),
        timeout_seconds=0,
    ) is True


def test_lower_priority_never_raises():
    # POSIX 返回 False（无 per-thread nice），Windows 返回 SetThreadPriority
    # 结果；两种平台都绝不抛。
    assert isinstance(lower_current_thread_priority(), bool)


# ── H片F:预热推迟到首屏后空闲窗(Windows 50901734834 L06 仍饿死)──
# E片串行化+步间0.3s让出后 L04 过、L06 仍 HTTP 0 约2.3分钟:单条
# 重导入链本身就够饿死事件循环,步间让出救不回步内长导入。契约改:
# 预热启动推迟到首屏后空闲窗(默认120s+静默),步前查请求活跃让出,
# 中间件不再内联导入指标(事件循环上等导入锁=全站 HTTP 0)。

import math
from pathlib import Path

from src.gateway.warmup_schedule import (
    RequestActivity,
    wait_for_idle_window,
)


class _FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def test_activity_quiet_is_inf_until_first_request_then_resets():
    activity = RequestActivity()
    assert activity.quiet_seconds(now=100.0) == math.inf
    activity.note(now=100.0)
    assert activity.quiet_seconds(now=103.5) == 3.5
    activity.note(now=104.0)
    assert activity.quiet_seconds(now=104.0) == 0.0


def test_idle_window_waits_min_delay_even_when_quiet():
    clock = _FakeClock()
    outcome = wait_for_idle_window(
        RequestActivity(),
        min_delay_seconds=120.0,
        quiet_seconds=10.0,
        max_defer_seconds=600.0,
        stop_event=threading.Event(),
        clock=clock,
        sleep=clock.sleep,
    )
    assert outcome == "idle"
    assert clock.now - 1000.0 >= 120.0


def test_idle_window_activity_pushes_start_until_quiet():
    clock = _FakeClock()
    activity = RequestActivity()
    activity.note(now=1000.0)

    def sleep(seconds):
        clock.now += seconds
        # 第 100 秒来一个请求:静默窗从它重新计,120s 到点也不能开跑。
        if clock.now >= 1100.0 and activity.quiet_seconds(now=clock.now) > 50:
            activity.note(now=1100.0)

    outcome = wait_for_idle_window(
        activity,
        min_delay_seconds=120.0,
        quiet_seconds=10.0,
        max_defer_seconds=600.0,
        stop_event=threading.Event(),
        clock=clock,
        sleep=sleep,
    )
    assert outcome == "idle"
    # 开跑时刻 >= 最后请求(1100)+静默10s,且不早于 min_delay(1120)。
    assert clock.now >= 1120.0
    assert activity.quiet_seconds(now=clock.now) >= 10.0


def test_idle_window_max_defer_caps_under_constant_activity():
    clock = _FakeClock()
    activity = RequestActivity()

    def sleep(seconds):
        clock.now += seconds
        activity.note(now=clock.now)  # 请求不断,永远不静默

    outcome = wait_for_idle_window(
        activity,
        min_delay_seconds=120.0,
        quiet_seconds=10.0,
        max_defer_seconds=180.0,
        stop_event=threading.Event(),
        clock=clock,
        sleep=sleep,
    )
    assert outcome == "max_defer"
    assert 180.0 <= clock.now - 1000.0 < 190.0


def test_idle_window_stop_releases_immediately():
    clock = _FakeClock()
    stop = threading.Event()
    stop.set()
    outcome = wait_for_idle_window(
        RequestActivity(),
        min_delay_seconds=120.0,
        quiet_seconds=10.0,
        max_defer_seconds=600.0,
        stop_event=stop,
        clock=clock,
        sleep=clock.sleep,
    )
    assert outcome == "stopped"
    assert clock.now == 1000.0


def test_idle_window_zero_delay_zero_quiet_is_immediate():
    clock = _FakeClock()
    outcome = wait_for_idle_window(
        RequestActivity(),
        min_delay_seconds=0.0,
        quiet_seconds=0.0,
        max_defer_seconds=600.0,
        stop_event=threading.Event(),
        clock=clock,
        sleep=clock.sleep,
    )
    assert outcome == "idle"
    assert clock.now == 1000.0


def test_steps_before_step_gate_can_abort_between_steps():
    events = []
    completed = run_steps_with_yield(
        [("a", lambda: events.append("a")),
         ("b", lambda: events.append("b"))],
        yield_seconds=0,
        stop_event=threading.Event(),
        run_step=lambda name, action: action(),
        sleep=lambda s: None,
        before_step=lambda name: name != "b",
    )
    assert completed == 1
    assert events == ["a"]


def test_main_wires_idle_deferral_defaults_and_no_inline_metrics_import():
    src = Path("src/gateway/main.py").read_text(encoding="utf-8")
    # 推迟窗 env 默认值钉死:首屏后120s+静默10s,最长推迟600s。
    assert 'env_clamped_float("JARVIS_WARMUP_IDLE_DELAY_S", 120.0, 0.0' in src
    assert 'env_clamped_float("JARVIS_WARMUP_QUIET_S", 10.0, 0.0' in src
    assert 'env_clamped_float("JARVIS_WARMUP_MAX_DEFER_S", 600.0, 0.0' in src
    # logging 中间件不得在事件循环上内联导入 prometheus(等导入锁
    # 冻结全站);指标只由后台预热步导入,预热前请求不计数。
    assert "trigger it inline" not in src
