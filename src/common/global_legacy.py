"""global_legacy 认领窗口适配器（Hughes 2026-12-18 09:40 PST 裁定）。

口径不变：``space_id=''``（或 NULL）= global_legacy，带 Space
上下文的读取不进（fail-closed）；登记后 30 天内未认领旧口径
可见，逾期默认不可见；数据绝不自动删除，认领后按该 Space
隔离恢复可见；登记时间以清单登记时刻为准。

双引擎 315A：窗口天数、截止、可见性、SQL cutoff 判定唯一
权威在 TS 核心 sidecar/src/global-legacy-judgement.ts（IPC
space.legacy_claim，global_legacy 信封），本模块只提取 typed
facts（claimed 布尔、epoch us）——space_id、日期原文不进
IPC。ISO 解析与 SQL 片段文本留 Python；核心不可用
fail-closed 抛错，绝不本地伪造可见性。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional, Tuple

from .iso_time import parse_iso_datetime

#: Hughes 裁定窗口天数的 Python 镜像（org_export 展示用）；
#: 判定权威在 TS 核心，镜像与核心由双侧测试钉等，改窗口
#: 必须改 TS 核心并同轮改此处。
LEGACY_CLAIM_WINDOW_DAYS = 30


def _judge(method: str, params: dict) -> dict:
    from src.dual_engine import global_legacy_judgement as contract

    return contract.judge(method, contract.GLOBAL_SPACE, params)


_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _epoch_us(value: datetime) -> int:
    delta = value.astimezone(timezone.utc) - _EPOCH
    return (delta.days * 86400 + delta.seconds) * 1000000 \
        + delta.microseconds


def _from_epoch_us(us: int, tz: Any) -> datetime:
    from datetime import timedelta

    return (_EPOCH + timedelta(microseconds=us)).astimezone(tz)


def parse_iso(value: Any) -> Optional[datetime]:
    """解析 ISO 时间；无时区按 UTC。解析不了返回 None。"""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        try:
            parsed = parse_iso_datetime(value.strip())
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def legacy_deadline(registered_at: Any) -> Optional[datetime]:
    """认领截止时刻；未登记返回 None（尚未进入逾期计算）。"""
    registered = parse_iso(registered_at)
    verdict = _judge("deadline", {
        "registered_us": _epoch_us(registered)
        if registered is not None else None,
    })
    deadline_us = verdict.get("deadline_us")
    if deadline_us is None:
        return None
    return _from_epoch_us(int(deadline_us), registered.tzinfo)


def legacy_visible(
    space_id: Any,
    legacy_registered_at: Any,
    *,
    now: Optional[datetime] = None,
) -> bool:
    """旧口径下该行是否默认可见（判定在 TS 核心）。

    已认领恒可见；global_legacy 登记后窗口内可见、逾期默认
    不可见；未登记视为可见。
    """
    registered = parse_iso(legacy_registered_at)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    verdict = _judge("visible", {
        "claimed": bool(str(space_id or "").strip()),
        "registered_us": _epoch_us(registered)
        if registered is not None else None,
        "now_us": _epoch_us(current),
    })
    return bool(verdict["visible"])


def legacy_sql_visible_clause(
    space_column: str,
    registered_column: str,
    *,
    now: Optional[datetime] = None,
) -> Tuple[str, Tuple[str, ...]]:
    """生成旧口径可见性的 SQL 片段 + 参数（cutoff 判定在 TS 核心）。

    返回的片段用 ``?`` 占位；命名参数风格的调用方自行替换。
    """
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    verdict = _judge("cutoff", {"now_us": _epoch_us(current)})
    cutoff = _from_epoch_us(
        int(verdict["cutoff_us"]), current.tzinfo).isoformat()
    clause = (
        f"({space_column} <> ''"
        f" OR {registered_column} IS NULL"
        f" OR {registered_column} = ''"
        f" OR {registered_column} >= ?)"
    )
    return clause, (cutoff,)


__all__ = [
    "LEGACY_CLAIM_WINDOW_DAYS",
    "legacy_deadline",
    "legacy_sql_visible_clause",
    "legacy_visible",
    "parse_iso",
]
