"""工人入口形状判定唯一权威（worker-check 2026-12-27）。

runner/scheduler/_support 共用：启用旗标、轮询间隔、审计
action/outcome/details/correlation、执行 id。垃圾一律读
False/None，调用方决定拒绝还是不启动；绝不让 "false" 真值
启动排程器、NaN/Inf 轮询进等待、details 伪造 action。
时长判定委托 supervisor_value，不另立一套。
"""
from __future__ import annotations

import math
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


MAX_DETAIL_KEYS = 64
MAX_DETAIL_ITEMS = 64
MAX_DETAIL_DEPTH = 4
MAX_DETAIL_TEXT = 512
_SENSITIVE = ("token", "secret", "password", "passwd", "api_key", "apikey",
              "authorization", "credential", "private_key")


def _sensitive_key(key: str) -> bool:
    low = key.lower()
    return any(part in low for part in _SENSITIVE)


def clean_detail_value(value: Any, _depth: int = 0) -> Any:
    """审计值清洗：有界标量/列表/dict，敏感键脱敏，垃圾读 None。

    容器 repr、NaN/Inf、天文文本/列表绝不骑行进审计（worker-check-b）。
    """
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if -(10 ** 15) <= value <= 10 ** 15 else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        if len(value) > MAX_DETAIL_TEXT:
            return value[:MAX_DETAIL_TEXT]
        return value
    if _depth >= MAX_DETAIL_DEPTH:
        return None
    if isinstance(value, (list, tuple)):
        return [clean_detail_value(item, _depth + 1)
                for item in list(value)[:MAX_DETAIL_ITEMS]]
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in list(value.items())[:MAX_DETAIL_KEYS]:
            if not isinstance(key, str) or not key or len(key) > 128:
                continue
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in key):
                continue
            out[key] = ("[redacted]" if _sensitive_key(key)
                        else clean_detail_value(item, _depth + 1))
        return out
    return None


def clean_details(value: Any) -> dict[str, Any] | None:
    """审计 details 只认文本键 dict；action 剥掉，值清洗脱敏有界。"""
    if not isinstance(value, dict):
        return None
    out: dict[str, Any] = {}
    for key, item in list(value.items())[:MAX_DETAIL_KEYS]:
        if not isinstance(key, str) or not key or len(key) > 128:
            return None
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in key):
            return None
        if key == "action":
            continue
        out[key] = ("[redacted]" if _sensitive_key(key)
                    else clean_detail_value(item))
    return out


def clean_checkpoint(value: Any) -> dict[str, Any] | None:
    """checkpoint 渲染清洗：同 details 口径，垃圾读 None。"""
    if not isinstance(value, dict):
        return None
    return clean_details(value)


def clean_rc(value: Any) -> int:
    """退出码只认真 int [0,255]；垃圾读 1（失败），不冒充成功。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 1
    return value if 0 <= value <= 255 else 1


def clean_found(value: Any) -> int:
    """启动扫描计数只认真 int；垃圾读 -1（扫描失败形状）。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return -1
    return value if -1 <= value <= 10 ** 9 else -1


def clean_audit_path(value: Any) -> str | None:
    """AUDIT_DB_PATH：有界单行文本，控制字符/天文长度拒绝。"""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 4096:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def clean_execution_id(value: Any) -> str | None:
    return clean_label(value)


def error_label(exc: BaseException) -> str:
    """错误只报类型，原文可含密钥绝不进审计/日志。"""
    return type(exc).__name__
