"""信号形状判定唯一权威（signal-check 2026-12-27）。

探针实证的残留缺陷：物理暂停 signum 垃圾崩、bool 装上
SIGHUP、越界崩而非诚实 unsupported；诊断日志信号收集遇
垃圾 logs 整表崩；拒绝/失败信号的容器 reason 原样骑行进
审计记录；网关信号适配器裸串 events 崩、容器 space_id/seq
骑行进 SSE 帧、``__str__`` 冒充事件类型。

本模块只判形状：垃圾读无信号/中性文案，绝不装信号、绝不
把容器 repr 写进审计/前端。kind/合并判定仍归 TS 核心。
"""
from __future__ import annotations

import signal as _signal
from typing import Any, Optional

MAX_REASON = 256
MAX_TYPE = 256
MAX_SPACE = 256
MAX_SEQ = 9007199254740991

__all__ = [
    "event_signal_parts", "log_entries", "reason_text",
    "signum_or_none",
]


def signum_or_none(raw: Any) -> Optional[int]:
    """真信号号：真 int（非 bool）且在本机信号表内，否则 None。"""
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    try:
        valid = {int(sig) for sig in _signal.Signals}
    except Exception:
        valid = set(range(1, 65))
    return int(raw) if int(raw) in valid else None


def reason_text(raw: Any, fallback: str) -> str:
    """真文本原因：单行有界，否则中性 fallback（不回吐垃圾）。"""
    if not isinstance(raw, str):
        return fallback
    text = raw.strip()
    if not text or len(text) > MAX_REASON:
        return fallback
    if any(ord(c) < 32 or ord(c) == 127 for c in text):
        return fallback
    return text


def log_entries(raw: Any) -> list[tuple[str, str]]:
    """日志表判定：只收真文本名/真文本内容的行，垃圾跳过。"""
    if not isinstance(raw, dict):
        return []
    out: list[tuple[str, str]] = []
    for name, text in raw.items():
        if isinstance(name, str) and isinstance(text, str):
            out.append((name, text))
    return out


def event_signal_parts(event: Any) -> Optional[tuple[str, Optional[str], int]]:
    """信号事件三件判定：真文本 type、真文本/None space_id、
    真 int seq；任一垃圾读无信号（None），不骑行进 SSE。"""
    event_type = getattr(event, "type", None)
    space_id = getattr(event, "space_id", None)
    seq = getattr(event, "seq", None)
    if not isinstance(event_type, str):
        return None
    event_type = event_type.strip()
    if not event_type or len(event_type) > MAX_TYPE:
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in event_type):
        return None
    if space_id is not None:
        if not isinstance(space_id, str):
            return None
        space_id = space_id.strip() or None
        if space_id is not None and len(space_id) > MAX_SPACE:
            return None
    if isinstance(seq, bool) or not isinstance(seq, int):
        return None
    if seq < 0 or seq > MAX_SEQ:
        return None
    return event_type, space_id, int(seq)
