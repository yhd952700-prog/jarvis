"""时间戳形状判定唯一权威（timestamp-check 2026-12-27）。

探针实证的残留缺陷：``JARVIS_CLOCK_JUMP_THRESHOLD_SECONDS``
垃圾值让 ``src._time`` 导入即崩、``inf`` 关掉墙钟跳变防护、
``nan``/负数永不重锚；epoch 渲染助手（_time 本地文本、sync
适配器、verification、ai_management 最后活动、metrics 按日
聚合）对 inf/天文值抛 OverflowError、把 bool 读成 1970；
多份 ``epoch_or_none`` 拷贝对天文 int 在 ``float()`` 处崩。

本模块只判形状：bool 永不是时刻，容器/非有限/超可渲染范围
读 None/空，绝不崩、绝不把垃圾渲染成假时间。各调用方保留
自己的口径（本地/UTC、零读空与否、数值串收不收）经参数
显式声明，不在此擅自统一。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import math
import unicodedata
from datetime import datetime, timezone
from typing import Any, Optional

#: datetime 可渲染 epoch 范围（0001-01-01 .. 9999-12-31 UTC）。
MIN_EPOCH = -62135596800.0
MAX_EPOCH = 253402300799.0

#: 墙钟跳变阈值默认与上界（秒）：超一天的「阈值」等于关防护。
DEFAULT_CLOCK_JUMP_THRESHOLD = 60.0
MAX_CLOCK_JUMP_THRESHOLD = 86400.0

__all__ = [
    "DEFAULT_CLOCK_JUMP_THRESHOLD",
    "MAX_CLOCK_JUMP_THRESHOLD",
    "MAX_EPOCH",
    "MIN_EPOCH",
    "clock_jump_threshold",
    "epoch_local_iso_or_none",
    "epoch_local_text_or_none",
    "epoch_utc_iso_or_empty",
    "epoch_utc_iso_or_none",
    "judged_epoch",
    "judged_finite_number",
]


def judged_finite_number(value: Any) -> Optional[float]:
    """有限真数值（bool/串/容器/NaN/inf/天文 int 读 None）。"""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return 0.0 if number == 0 else number


def _numeric_text(value: str) -> Optional[float]:
    """数值串唯一拼写：NFKC 一身份，下划线/隐形控制符拒绝。

    ``float()`` 本会收 ``1_000`` 影子拼写，与其他数值权威
    口径不一致；全角数字经 NFKC 读真值。exact str 才进，
    evil 子类 strip 钩子不跑（调用方已 exact 判定）。
    """
    if len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value).strip()
    if not text or "_" in text:
        return None
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           for ch in text):
        return None
    try:
        return float(text)
    except (OverflowError, ValueError):
        return None


def judged_epoch(
    value: Any,
    *,
    minimum: Optional[float] = MIN_EPOCH,
    maximum: Optional[float] = MAX_EPOCH,
    allow_str: bool = False,
) -> Optional[float]:
    """epoch 秒判定：垃圾读 None，绝不崩。

    ``allow_str`` 只给旧面本就 ``float(value)`` 收数值串的
    出口保留契约；存量数值列口径默认拒串。
    """
    if allow_str is True and type(value) is str:
        value = _numeric_text(value)
        if value is None:
            return None
    number = judged_finite_number(value)
    if number is None:
        return None
    low = None if minimum is None else judged_finite_number(minimum)
    high = None if maximum is None else judged_finite_number(maximum)
    if (minimum is not None and low is None) or (
            maximum is not None and high is None):
        return None
    if low is not None and number < low:
        return None
    if high is not None and number > high:
        return None
    return number


def _render(epoch: float, tz, fmt: Optional[str]) -> Optional[str]:
    try:
        moment = datetime.fromtimestamp(epoch, tz=tz)
    except (OverflowError, OSError, ValueError):
        return None
    return moment.strftime(fmt) if fmt else moment.isoformat()


def epoch_utc_iso_or_none(value: Any, *, allow_str: bool = False,
                          zero_is_none: bool = False) -> Optional[str]:
    epoch = judged_epoch(value, allow_str=allow_str)
    if epoch is None or (zero_is_none and epoch == 0):
        return None
    return _render(epoch, timezone.utc, None)


def epoch_utc_iso_or_empty(value: Any, *, allow_str: bool = False,
                           zero_is_empty: bool = True) -> str:
    """同步面口径：垃圾/零读空串（最旧），绝不崩整批同步。"""
    return epoch_utc_iso_or_none(
        value, allow_str=allow_str, zero_is_none=zero_is_empty) or ""


def epoch_local_iso_or_none(value: Any, *,
                            allow_str: bool = False) -> Optional[str]:
    epoch = judged_epoch(value, allow_str=allow_str)
    if epoch is None:
        return None
    return _render(epoch, None, None)


def epoch_local_text_or_none(value: Any) -> Optional[str]:
    """epoch 秒 -> 本地 ``YYYY-MM-DD HH:MM:SS``，垃圾读 None。

    旧面 ``float(value)`` 收数值串的契约保留；bool 不再读
    成 1970，inf/天文不再 OverflowError 崩调用方。
    """
    epoch = judged_epoch(value, allow_str=True)
    if epoch is None:
        return None
    return _render(epoch, None, "%Y-%m-%d %H:%M:%S")


def clock_jump_threshold(raw: Any) -> float:
    """env 墙钟跳变阈值判定：垃圾回默认，绝不崩导入/关防护。"""
    if type(raw) is str:
        raw = _numeric_text(raw)
        if raw is None:
            return DEFAULT_CLOCK_JUMP_THRESHOLD
    number = judged_finite_number(raw)
    if number is None or not 0 < number <= MAX_CLOCK_JUMP_THRESHOLD:
        return DEFAULT_CLOCK_JUMP_THRESHOLD
    return number
