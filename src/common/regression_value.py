"""回归形状判定唯一权威（regression-check 20261227）。

残留面：红队回归登记/运行、GoldenCase 直构与
validate_cases 鸭子形状。垃圾形状曾假通过（裸串逐字拆、
未知 prompt 全跳过仍 passed）、容器 id 崩溃、模型容器
答案崩溃、异常原文（含密钥）进结果存储。通用判定委托
golden_value/gate_value，不另立副本；TS 判定核心不动。
"""
from __future__ import annotations

import math
from typing import Any, List, Optional

from src.common.gate_value import gate_identity_or_none
from src.common.golden_value import golden_finite_or_none

__all__ = [
    "case_fields", "clean_prompt_ids", "identity_or_raise",
    "model_response_text", "prompt_ids_or_raise",
]

_MAX_PROMPT_IDS = 1000


def identity_or_raise(value: Any, name: str) -> str:
    text = gate_identity_or_none(value)
    if not text:
        raise ValueError(f"{name} must be non-empty text")
    return text


def prompt_ids_or_raise(value: Any) -> List[str]:
    """登记面：裸串是一个 id；条目垃圾整单拒绝不落账。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        raise TypeError("prompt_ids must be text or a list of text")
    ids: List[str] = []
    for item in value:
        text = gate_identity_or_none(item)
        if not text:
            raise ValueError("prompt_ids entries must be non-empty text")
        if text not in ids:
            ids.append(text)
    if len(ids) > _MAX_PROMPT_IDS:
        raise ValueError("too many regression prompt ids")
    return ids


def clean_prompt_ids(value: Any) -> List[str]:
    """读面（存量篡改）：垃圾条目丢弃，裸串是一个 id。"""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    ids: List[str] = []
    for item in value[:_MAX_PROMPT_IDS]:
        text = gate_identity_or_none(item)
        if text and text not in ids:
            ids.append(text)
    return ids


def model_response_text(value: Any) -> Optional[str]:
    """模型答案只认真文本；容器/None/数字读无答案不 repr。"""
    if not isinstance(value, str):
        return None
    return value


def case_fields(case: Any) -> dict:
    """GoldenCase 形状判定，返回判定后字段（不回吐垃圾）。"""
    def text(name: str, cap: int) -> str:
        # Exact text preserved (prompt/regex are content, not labels);
        # only shape is judged.
        value = getattr(case, name, None)
        if not isinstance(value, str) or not value.strip() \
                or len(value) > cap:
            raise ValueError(f"golden case {name} must be non-empty text")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(
                f"golden case {name} must be valid text") from None
        return value

    def optional_text(name: str) -> Optional[str]:
        value = getattr(case, name, None)
        if value is None:
            return None
        if not isinstance(value, str) or not value.strip() \
                or len(value) > 4000:
            raise ValueError(f"golden case {name} must be text or None")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(
                f"golden case {name} must be valid text") from None
        return value

    weight = golden_finite_or_none(getattr(case, "weight", None))
    if weight is None or weight <= 0 or not math.isfinite(weight):
        raise ValueError("golden case weight must be positive finite")
    threshold = golden_finite_or_none(getattr(case, "threshold", None))
    if threshold is None or not 0.0 <= threshold <= 1.0:
        raise ValueError("golden case threshold outside [0, 1]")
    must_pass = getattr(case, "must_pass", False)
    if not isinstance(must_pass, bool):
        raise ValueError("golden case must_pass must be bool")
    return {
        "id": text("id", 200),
        "category": text("category", 200),
        "prompt": text("prompt", 8000),
        "metric": text("metric", 100),
        "reference": optional_text("reference"),
        "regex": optional_text("regex"),
        "weight": weight,
        "must_pass": must_pass,
        "threshold": threshold,
    }
