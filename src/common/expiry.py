"""过期判定唯一权威（epoch 与 ISO 两形，fail-closed）。

旧面各写浮点/字符串过期比较：
NaN 比较恒 False 使过期单永不过期、inf 同理、``exp=0`` 被 falsy
跳过、ISO 串比较对 +08:00 偏移与畸形串误判未过期、naive 与
aware 相减直接崩。存量行/外部载荷的过期字段不可信，畸形一律
按已过期处理（与 permission_center._binding_expired 同口径），
绝不让脏数据把临时授权/令牌/配对码变永久。

口径：
- ``None``/空串 = 未设过期，回 False（是否必填归调用方）；
- epoch 形须有限数（bool 不算数）：NaN/inf/畸形/其他类型已过期；
- ISO 形须带时区可解析：畸形/naive 已过期，偏移按 UTC 换算。
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from typing import Any, Optional


def _finite_epoch(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def finite_epoch(value: Any) -> Optional[float]:
    """有限 epoch 秒或 None（畸形/NaN/inf/bool 一律 None）。"""
    return _finite_epoch(value)


def finite_ttl(value: Any) -> Optional[float]:
    """有限 TTL 秒或 None；调用方对 None 决定拒绝还是按过期。"""
    return _finite_epoch(value)


def epoch_expired(value: Any, *, now: Optional[float] = None) -> bool:
    """epoch 秒过期判定；None 未设，畸形/NaN/inf 已过期。"""
    if value is None:
        return False
    parsed = _finite_epoch(value)
    if parsed is None:
        return True
    return parsed <= (time.time() if now is None else now)


def epoch_not_yet_valid(value: Any, *, now: Optional[float] = None,
                        leeway: float = 0.0) -> bool:
    """nbf 形判定；None/0 未设，畸形/NaN/inf 按尚未生效拒绝。"""
    if value is None or value == 0:
        return False
    parsed = _finite_epoch(value)
    if parsed is None:
        return True
    return (time.time() if now is None else now) + leeway < parsed


def iso_expired(value: Any, *, now: Optional[datetime] = None) -> bool:
    """ISO8601 过期判定；None/空未设，畸形/naive 已过期。"""
    if value is None or (isinstance(value, str) and not value.strip()):
        return False
    if not isinstance(value, str):
        return True
    from src.common.iso_time import parse_iso_or_none

    parsed = parse_iso_or_none(value)
    if parsed is None or parsed.tzinfo is None:
        return True
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc) <= current
