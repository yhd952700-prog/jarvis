"""global_legacy 认领窗口的单一规则（Hughes 2026-12-18 09:40 PST 裁定）。

口径（各记忆域共用，禁止各域自造天数/算法）：

* ``space_id=''``（或 NULL）= global_legacy：归属未定，不属于任何
  Space，带 Space 上下文的读取一律不进（fail-closed，防串读）；
  ``global`` 只代表**当前 Space 内共享**，不是跨公司共享。
* 清单登记时间 ``legacy_registered_at`` 起 30 天内，未认领条目在
  旧口径（无 Space 上下文）下仍可见并标注 global_legacy；
  超过 30 天未认领 → 默认不可见（旧口径也不再显示）。
* 数据绝不自动删除：逾期条目仍在认领清单里，认领到某个 Space
  后按该 Space 的隔离规则恢复可见。
* 登记时间以「清单给出/登记」时刻为准，不是条目创建时间：
  存量行在迁移时统一登记为迁移时刻，避免老条目一上线就逾期；
  新写入的无 Space 条目以写入时刻登记。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Tuple

from .iso_time import parse_iso_datetime

#: Hughes 裁定：清单给出后 30 天未认领默认不可见。
LEGACY_CLAIM_WINDOW_DAYS = 30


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
    if registered is None:
        return None
    return registered + timedelta(days=LEGACY_CLAIM_WINDOW_DAYS)


def legacy_visible(
    space_id: Any,
    legacy_registered_at: Any,
    *,
    now: Optional[datetime] = None,
) -> bool:
    """旧口径下该行是否默认可见。

    已认领（space_id 非空）恒可见（可见范围由 Space 隔离另行判定）；
    global_legacy 在登记后 30 天内可见，逾期默认不可见。
    未登记（迁移尚未跑到的瞬态）视为可见——各 store 在连接期
    先登记存量行再对外读，登记后即进入 30 天窗口。
    """
    if str(space_id or "").strip():
        return True
    deadline = legacy_deadline(legacy_registered_at)
    if deadline is None:
        return True
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current <= deadline


def legacy_sql_visible_clause(
    space_column: str,
    registered_column: str,
    *,
    now: Optional[datetime] = None,
) -> Tuple[str, Tuple[str, ...]]:
    """生成旧口径可见性的 SQL 片段 + 参数（SQLite/PG 通用占位符由调用方定）。

    返回的片段用 ``?`` 占位；命名参数风格的调用方自行替换。
    逻辑与 :func:`legacy_visible` 一致：已认领行、未登记行、
    登记未满 30 天的行可见；逾期 global_legacy 不可见。
    """
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    cutoff = (current - timedelta(days=LEGACY_CLAIM_WINDOW_DAYS)).isoformat()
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
