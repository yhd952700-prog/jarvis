"""统一长列表分页规格（产品升级剩余项）。

界面规格：共N条 + 加载更多 + 排序 + 多选全选 + 截断明示。
后端契约：任何长列表响应必须带 total/has_more/next_offset/truncated，
绝不静默截断。limit 钳制 1..500，offset >=0。
"""
from __future__ import annotations

MAX_LIMIT = 500
DEFAULT_LIMIT = 50


def clamp_page(limit=None, offset=0):
    try:
        limit = int(limit) if limit is not None else DEFAULT_LIMIT
    except (TypeError, ValueError):
        limit = DEFAULT_LIMIT
    try:
        offset = int(offset)
    except (TypeError, ValueError):
        offset = 0
    return max(1, min(MAX_LIMIT, limit)), max(0, offset)


def paginate(items, limit=None, offset=0, total=None):
    """items 为全量或已分页切片；total 缺省取 len(items)（全量时）。"""
    limit, offset = clamp_page(limit, offset)
    items = list(items)
    if total is None:
        total = len(items)
        page = items[offset:offset + limit]
    else:
        page = items[:limit]
    has_more = offset + len(page) < total
    return {
        "items": page,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": has_more,
        "next_offset": offset + len(page) if has_more else None,
        "truncated": has_more,
    }
