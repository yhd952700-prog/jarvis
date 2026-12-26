"""统一长列表分页规格（产品升级剩余项）。

界面规格：共N条 + 加载更多 + 排序 + 多选全选 + 截断明示。
后端契约：任何长列表响应必须带 total/has_more/next_offset/truncated，
绝不静默截断。limit 钳制 1..500，offset 0..MAX_OFFSET。

分页判定唯一权威：畸形输入（bool/NaN/inf/字符串/巨数）一律归一，
绝不让负 limit 进 SQL（SQLite 负 LIMIT = 无限）或负切片切出尾部，
巨 offset 不得溢出 SQLite INTEGER 绑定（OverflowError 500）。
"""
from __future__ import annotations

MAX_LIMIT = 500
DEFAULT_LIMIT = 50
# 与 account_memory 路由 offset le=1000000 同口径：足够深翻页，
# 又远低于 SQLite INTEGER 上限。
MAX_OFFSET = 1_000_000


def _coerce_int(value, default):
    if isinstance(value, bool) or value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return default


def clamp_limit(limit=None, *, default=DEFAULT_LIMIT, max_limit=MAX_LIMIT):
    """limit 归一到 [1, max_limit]；None/畸形回落 default（再钳制）。"""
    fallback = max(1, min(max_limit, _coerce_int(default, DEFAULT_LIMIT)))
    value = _coerce_int(limit, fallback)
    return max(1, min(max_limit, value))


def clamp_offset(offset=0, *, max_offset=MAX_OFFSET):
    """offset 归一到 [0, max_offset]；畸形回落 0。"""
    return max(0, min(max_offset, _coerce_int(offset, 0)))


def clamp_page(limit=None, offset=0, *, default_limit=DEFAULT_LIMIT,
               max_limit=MAX_LIMIT, max_offset=MAX_OFFSET):
    return (
        clamp_limit(limit, default=default_limit, max_limit=max_limit),
        clamp_offset(offset, max_offset=max_offset),
    )


def paginate(items, limit=None, offset=0, total=None):
    """items 为全量或已分页切片；total 缺省取 len(items)（全量时）。"""
    limit, offset = clamp_page(limit, offset)
    items = list(items)
    if total is None:
        total = len(items)
        page = items[offset:offset + limit]
    else:
        # total 畸形（负/bool/inf）不得小于本页实际可见下界。
        total = max(offset + min(len(items), limit),
                    _coerce_int(total, offset + len(items)))
        page = items[:limit]
    has_more = offset + len(page) < total
    # 空页但 has_more（调用方切片与 total 不一致）时 next_offset
    # 必须前进，否则客户端按 next_offset 续翻会死循环。
    next_offset = None
    if has_more:
        next_offset = offset + len(page) if page else offset + limit
    return {
        "items": page,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
        "next_offset": next_offset,
        "truncated": has_more,
    }
