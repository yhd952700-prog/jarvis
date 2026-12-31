"""lifespan 重启事件复位负测（2026-12-26）。

同 app 二次 lifespan（同进程重启）不得复用上一轮的
background_stop / first_screen_served Event 对象：
- 旧事件 clear() 会复活上一轮未 join 的延后线程（排程器/预热），
  与新一轮双跑；
- first_screen_served 不清除则重启后首屏门失效，重导入链
  不再等本轮首屏。
每轮换新对象、旧对象保持置位、本轮闭包捕获本轮引用。
"""
from __future__ import annotations

import ast
import pathlib
import threading
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_reset_lifespan_events_replaces_objects_and_keeps_old_set():
    from src.gateway.main import _reset_lifespan_events

    app = types.SimpleNamespace(state=types.SimpleNamespace())
    old_stop = threading.Event()
    old_stop.set()  # 上一轮 shutdown 置位
    old_first = threading.Event()
    old_first.set()  # 上一轮首屏已发
    app.state.background_stop = old_stop
    app.state.first_screen_served = old_first

    stop, first = _reset_lifespan_events(app)

    # 新一轮：全新对象、未置位，app.state 指向新对象（console
    # 静态面动态读 app.state 置位首屏，必须落到本轮事件）。
    assert stop is not old_stop and not stop.is_set()
    assert first is not old_first and not first.is_set()
    assert app.state.background_stop is stop
    assert app.state.first_screen_served is first
    # 旧对象保持置位：上一轮延后线程捕获的引用仍见 stopped，
    # 不被新一轮启动复活。
    assert old_stop.is_set()
    assert old_first.is_set()


def test_reset_lifespan_events_first_run_creates_events():
    from src.gateway.main import _reset_lifespan_events

    app = types.SimpleNamespace(state=types.SimpleNamespace())
    stop, first = _reset_lifespan_events(app)
    assert isinstance(stop, threading.Event) and not stop.is_set()
    assert isinstance(first, threading.Event) and not first.is_set()


def test_lifespan_captures_run_events_not_dynamic_app_state():
    src = (ROOT / "src/gateway/main.py").read_text()
    tree = ast.parse(src)
    lifespan = next(
        n for n in ast.walk(tree)
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "lifespan"
    )
    segment = ast.get_source_segment(src, lifespan) or ""
    # 启动段经唯一入口换新事件，不再 clear 复用旧对象。
    assert "_reset_lifespan_events(app)" in segment
    assert "background_stop.clear()" not in segment
    # 延后线程闭包捕获本轮事件：动态读 app.state 会让旧线程
    # 在重启后读到新事件而复活。shutdown 段读 app.state 是
    # 本轮对象（置位它），不在此列——只查 yield 前启动段。
    startup = segment.split("yield", 1)[0]
    assert "app.state.background_stop" not in startup
    assert "app.state.first_screen_served" not in startup
