"""提醒判定唯一权威（alert-check 20261227）。

残留面：成本提醒本体/读面、提醒推送负载标签与熔断事件 id、
预算提醒入口形状。通知中心归 notify_value、系统告警归
warning_value、投递归 delivery_value，本模块不重判。
文本判定委托 warning_value，数值只认真有限数。
"""
from __future__ import annotations

import math
from typing import Any, Optional

from src.common.warning_value import label_or_none, message_or_none

_TAG_MAX = 128


def alert_name_or_none(value: Any) -> Optional[str]:
    """提醒名/预算名：单行有界真文本，容器/换行读 None。"""
    return label_or_none(value)


def alert_message_or_none(value: Any) -> Optional[str]:
    """提醒正文：有界真文本，容器读 None。"""
    if not isinstance(value, str) or not value.strip():
        return None
    return message_or_none(value[:2000]) if len(value) <= 2000 else None


def alert_number_or_none(value: Any, *, low: float = 0.0,
                         high: float = 1e12,
                         exclusive_low: bool = False) -> Optional[float]:
    """有限真数值（bool/串/NaN/inf 读 None），有界。"""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    if number < low or number > high:
        return None
    if exclusive_low and number == low:
        return None
    return number


def alert_epoch_or_none(value: Any) -> Optional[float]:
    return alert_number_or_none(value, low=0.0, high=4102444800.0)


def alert_tag(prefix: str, identity: Any) -> str:
    """推送 tag：只认真文本身份，清洗换行并封顶，垃圾读通用 tag。"""
    name = label_or_none(identity)
    if name is None:
        return prefix.rstrip("-")[:_TAG_MAX]
    tag = f"{prefix}{name}"
    return tag[:_TAG_MAX]


def alert_count(value: Any) -> int:
    """事件计数：真非负 int 才认，垃圾/NaN/负读 0。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 0 <= value <= 10**9 else 0


def alert_flag(value: Any) -> bool:
    """旗标只认真 True（"false"/1 不算）。"""
    return value is True


def alert_mapping_or_empty(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def alert_text_or_empty(value: Any) -> str:
    """身份文本：真文本 strip，容器读空（不 repr 骑行）。"""
    name = label_or_none(value)
    return name or ""


def alert_store_path_or_none(value: Any) -> Optional[str]:
    """告警库路径：真文本/PathLike 非空无 NUL，容器/空读 None。"""
    import os
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            return None
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        return None
    return value


def alert_hash_alg_or_none(value: Any) -> Optional[str]:
    """hash_alg 只认已知算法名，容器/未知读 None（未验不回落）。"""
    return value if type(value) is str and value == "sha256" else None


def alert_chain_or_none(value: Any) -> Optional[list]:
    """hash_chain 只认有界十六进制串列表，坏环整链读 None。"""
    if not isinstance(value, list) or len(value) > 100000:
        return None
    for item in value:
        if (not isinstance(item, str) or not 16 <= len(item) <= 256
                or any(c not in "0123456789abcdef" for c in item)):
            return None
    return list(value)


_ALERT_FILTER_KEYS = frozenset(
    {"severity", "state", "source", "alert_type", "metric_name"})


def alert_filters_or_none(value: Any) -> Optional[dict]:
    """告警过滤：只认白名单键 dict，垃圾读 None（调用方读空结果）。"""
    if value is None:
        return {}
    if not isinstance(value, dict):
        return None
    if any(k not in _ALERT_FILTER_KEYS for k in value):
        return None
    return dict(value)


def alert_operator_fact(value: Any) -> str:
    """算子事实过 IPC：只认有界标签串，未知串原样（TS 判未知不
    触发），容器/垃圾读空串（未知算子），绝不 repr 骑行。"""
    return label_or_none(value) or ""


def alert_metrics_or_empty(value: Any) -> dict:
    """指标快照：只认 dict，垃圾读空（缺指标跳过不触发）。"""
    return value if isinstance(value, dict) else {}


def judged_alert_space(value: Any) -> Optional[str]:
    """双引擎告警信封 Space：有界单 token，垃圾读 None。"""
    from src.common.failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_alert_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_alert_params(value: Any) -> Optional[dict]:
    """真映射 params，secret 键丢弃；裸串/容器读 None。"""
    from src.common.failure_value import failure_params_or_none

    return failure_params_or_none(value)


def alert_error_parts(error: Any, label: str) -> dict:
    """判定错误部件；中性标签，容器不 repr 骑行。"""
    from src.common.failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = label
    return parts
