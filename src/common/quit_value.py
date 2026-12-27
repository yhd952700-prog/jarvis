"""Quit judgement sole authority (quit-check 2026-12-27).

Residual quit surfaces took tampered shapes straight into quit
verdicts: ``_closing="false"`` blocked desktop quit forever, a
garbage stop result crashed ``_quit`` before the tray/native
window were destroyed, a container quit source rode into the
stop attribution, ``_quitting="false"`` let the native window
close for real (orphan gateway), and a float tray menu id
matched the quit item. Garbage now fails closed: only a real
True quits/closes, only a true int menu id dispatches, stop
results are cleaned to judged fields, nothing echoes.
Flag judgement delegates to ``restart_value.judged_flag``.
"""
from __future__ import annotations

import contextlib
import math
import re
import threading
from typing import Any, Optional

from .restart_value import judged_flag

__all__ = [
    "call_quietly",
    "join_thread_quietly",
    "label_config_quietly",
    "menu_id_or_none",
    "menu_items_clean",
    "quit_flag",
    "quit_source_or_default",
    "quit_source_or_empty",
    "stop_event_or_new",
    "stop_result_clean",
]

_TOKEN = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


def quit_flag(value: Any) -> bool:
    """Only a real True is closing/quitting; garbage is not."""
    return judged_flag(value)


def quit_source_or_default(value: Any, default: str = "button") -> str:
    """Bounded token source only; containers never ride as repr."""
    if isinstance(value, str) and _TOKEN.match(value):
        return value
    return default if isinstance(default, str) and _TOKEN.match(default) else "button"


def quit_source_or_empty(value: Any) -> str:
    return value if isinstance(value, str) and _TOKEN.match(value) else ""


def stop_result_clean(result: Any) -> dict:
    """Stop result quit may read; garbage reads unknown/not stopped."""
    if not isinstance(result, dict):
        return {"stopped": False, "graceful": False, "forced": False,
                "inflight_cancelled": False, "elapsed": None}
    elapsed = result.get("elapsed")
    if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) \
            or not math.isfinite(float(elapsed)) or float(elapsed) < 0:
        elapsed = None
    else:
        elapsed = float(elapsed)
    return {
        "stopped": result.get("stopped") is True,
        "graceful": result.get("graceful") is True,
        "forced": result.get("forced") is True,
        "inflight_cancelled": result.get("inflight_cancelled") is True,
        "elapsed": elapsed,
    }


def menu_id_or_none(value: Any) -> Optional[int]:
    """True int menu id only; float/bool/text never dispatch."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 0xFFFF else None


def menu_items_clean(items: Any) -> tuple:
    """(id, action, label) rows judged; garbage rows skipped."""
    if not isinstance(items, (list, tuple)):
        return ()
    out = []
    for row in items:
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            continue
        menu_id = menu_id_or_none(row[0])
        action = row[1] if isinstance(row[1], str) and _TOKEN.match(row[1]) else None
        label = row[2][:128] if isinstance(row[2], str) else ""
        if menu_id is not None and action is not None:
            out.append((menu_id, action, label))
    return tuple(out)


def stop_event_or_new(value: Any) -> threading.Event:
    return value if isinstance(value, threading.Event) else threading.Event()


def join_thread_quietly(thread: Any, timeout: float) -> None:
    """Join a real alive thread only; garbage never crashes quit."""
    if isinstance(thread, threading.Thread):
        with contextlib.suppress(Exception):
            if thread.is_alive():
                thread.join(timeout=timeout)


def label_config_quietly(labels: Any, key: str, text: str) -> None:
    if isinstance(labels, dict):
        label = labels.get(key)
        config = getattr(label, "config", None)
        if callable(config):
            with contextlib.suppress(Exception):
                config(text=text)


def call_quietly(obj: Any, method: str) -> None:
    """Call a real cleanup method only; garbage never blocks quit."""
    fn = getattr(obj, method, None) if obj is not None else None
    if callable(fn):
        with contextlib.suppress(Exception):
            fn()
