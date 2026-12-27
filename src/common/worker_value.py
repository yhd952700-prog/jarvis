"""工人入口形状判定唯一权威（worker-check 2026-12-27）。

runner/scheduler/_support 共用：启用旗标、轮询间隔、审计
action/outcome/details/correlation、执行 id。垃圾一律读
False/None，调用方决定拒绝还是不启动；绝不让 "false" 真值
启动排程器、NaN/Inf 轮询进等待、details 伪造 action。
时长判定委托 supervisor_value，不另立一套。
"""
from __future__ import annotations

from typing import Any

from src.common.supervisor_value import clean_seconds, clean_text_or_none

MAX_POLL_INTERVAL = 3600.0
MAX_SCAN_REPORT = 20


def clean_flag(value: Any) -> bool:
    """启用旗标只有真 True。"""
    return value is True


def clean_poll_interval(value: Any) -> float | None:
    """轮询间隔：有限正数封顶；NaN/Inf/负数/容器读 None。"""
    return clean_seconds(
        value, minimum=0.0, exclusive_minimum=True,
        maximum=MAX_POLL_INTERVAL)


def clean_label(value: Any) -> str | None:
    """审计 action/outcome/correlation：单行有界真文本。"""
    if not isinstance(value, str) or value != value.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return None
    return clean_text_or_none(value)


def clean_details(value: Any) -> dict[str, Any] | None:
    """审计 details 只认文本键 dict；action 键剥掉防伪造。"""
    if not isinstance(value, dict):
        return None
    out: dict[str, Any] = {}
    for key, item in value.items():
        if not isinstance(key, str) or not key:
            return None
        if key == "action":
            continue
        out[key] = item
    return out


def clean_execution_id(value: Any) -> str | None:
    return clean_label(value)


def error_label(exc: BaseException) -> str:
    """错误只报类型，原文可含密钥绝不进审计/日志。"""
    return type(exc).__name__
