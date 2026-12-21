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
