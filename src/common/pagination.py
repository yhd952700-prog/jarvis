"""统一长列表分页规格（产品升级剩余项）。

界面规格：共N条 + 加载更多 + 排序 + 多选全选 + 截断明示。
后端契约：任何长列表响应必须带 total/has_more/next_offset/truncated，
绝不静默截断。limit 钳制 1..500，offset 0..MAX_OFFSET。

分页判定唯一权威是 TS 核心 ``list.pagination``
（sidecar/src/pagination-judgement.ts，双引擎 324 批 A）：
limit/offset 钳制与畸形回落、paginate 的 total 归一、
has_more、next_offset 必前进、truncated 全归 TS；本模块只
提取 typed facts（value 类别 + int() 转换后的十进制串，
大整数经 TS BigInt 保持精确，条目切片按判定
page_start/page_len 在本地做，条目原文不进 IPC）。
核心不可用读 limit 1 / offset 0 fail-closed，paginate
无核心时抛错明示，绝不本地编造无界判定或静默截断。
此前 Python 判定已删。
"""
from __future__ import annotations

MAX_LIMIT = 500
DEFAULT_LIMIT = 50
# 与 account_memory 路由 offset le=1000000 同口径：足够深翻页，
# 又远低于 SQLite INTEGER 上限。
MAX_OFFSET = 1_000_000


def _fact(value):
    """探针：类别 + int() 十进制串；判定在 TS。"""
    if value is None:
        return {"kind": "none", "value": None}
    if isinstance(value, bool):
        return {"kind": "bool", "value": None}
    try:
        return {"kind": "value", "value": str(int(value))}
    except (TypeError, ValueError, OverflowError):
        return {"kind": "invalid", "value": None}


def _judge(method, params):
    from src.dual_engine.pagination_judgement import judge

    return judge(method, "global_legacy", params)


def _int_verdict(verdict, key):
    value = verdict.get(key) if isinstance(verdict, dict) else None
    if isinstance(value, str) and value.lstrip("-").isdigit():
        return int(value)
    raise ValueError(f"pagination verdict missing {key}")


def _bool_verdict(verdict, key):
    value = verdict.get(key) if isinstance(verdict, dict) else None
    if not isinstance(value, bool):
        raise ValueError(f"pagination verdict missing {key}")
    return value


def clamp_limit(limit=None, *, default=DEFAULT_LIMIT, max_limit=MAX_LIMIT):
    """limit 归一到 [1, max_limit]；None/畸形回落 default（再钳制）。"""
    try:
        verdict = _judge("clamp_limit", {
            "limit": _fact(limit), "default": _fact(default),
            "max_limit": str(int(max_limit))})
        return _int_verdict(verdict, "limit")
    except Exception:
        # 核心不可用/判定畸形：1 条 fail-closed，不无界。
        # max_limit 畸形照旧抛（调用方传的都是字面量）：
        int(max_limit)
        return 1


def clamp_offset(offset=0, *, max_offset=MAX_OFFSET):
    """offset 归一到 [0, max_offset]；畸形回落 0。"""
    try:
        verdict = _judge("clamp_offset", {
            "offset": _fact(offset),
            "max_offset": str(int(max_offset))})
        return _int_verdict(verdict, "offset")
    except Exception:
        int(max_offset)
        return 0


def clamp_page(limit=None, offset=0, *, default_limit=DEFAULT_LIMIT,
               max_limit=MAX_LIMIT, max_offset=MAX_OFFSET):
    try:
        verdict = _judge("clamp_page", {
            "limit": _fact(limit), "offset": _fact(offset),
            "default": _fact(default_limit),
            "max_limit": str(int(max_limit)),
            "max_offset": str(int(max_offset))})
        return (_int_verdict(verdict, "limit"),
                _int_verdict(verdict, "offset"))
    except Exception:
        int(max_limit)
        int(max_offset)
        return (1, 0)


def paginate(items, limit=None, offset=0, total=None):
    """items 为全量或已分页切片；total 缺省取 len(items)（全量时）。

    元判定（total/has_more/next_offset/truncated/page 范围）
    在 TS 核心；核心不可用抛 RuntimeError 明示，不静默截断。
    """
    # page-check: bare string char-split / None crash; only a
    # real sequence of items pages.
    if isinstance(items, (str, bytes)) or items is None:
        raise TypeError("paginate items must be a sequence")
    items = list(items)
    try:
        verdict = _judge("paginate", {
            "limit": _fact(limit), "offset": _fact(offset),
            "default": _fact(DEFAULT_LIMIT),
            "max_limit": str(MAX_LIMIT),
            "max_offset": str(MAX_OFFSET),
            "items_len": str(len(items)),
            "total": None if total is None else _fact(total)})
        page_start = _int_verdict(verdict, "page_start")
        page_len = _int_verdict(verdict, "page_len")
        has_more = verdict.get("has_more")
        if not isinstance(has_more, bool):
            raise ValueError("pagination verdict missing has_more")
        next_offset = verdict.get("next_offset")
        return {
            "items": items[page_start:page_start + page_len],
            "total": _int_verdict(verdict, "total"),
            "limit": _int_verdict(verdict, "limit"),
            "offset": _int_verdict(verdict, "offset"),
            "has_more": has_more,
            "next_offset": (None if next_offset is None
                            else _int_verdict(verdict, "next_offset")),
            "truncated": _bool_verdict(verdict, "truncated"),
        }
    except Exception as exc:
        raise RuntimeError(
            "pagination core unavailable: "
            f"{type(exc).__name__}") from exc
