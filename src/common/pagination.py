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
# Fact magnitudes cap here: still above every caller bound, so
# clamp semantics are unchanged, but a 200k-digit int never
# stringifies into IPC and a tampered verdict never refills
# an unbounded page (query-check-c).
_FACT_CAP = 10 ** 18


def _capped(number):
    return max(-_FACT_CAP, min(_FACT_CAP, number))


def _fact(value):
    """探针：类别 + int() 十进制串；判定在 TS。

    Exact shapes only (query-check-c): an evil ``__int__`` or
    int/str subclass hook never runs, containers never repr
    into IPC.  Spec coercions stay: exact str (" 10 ") and
    exact float (3.7 -> 3) still probe as values.
    """
    if value is None:
        return {"kind": "none", "value": None}
    if type(value) is bool:
        return {"kind": "bool", "value": None}
    if type(value) is int:
        return {"kind": "value", "value": str(_capped(value))}
    if type(value) is float:
        if value != value or value in (float("inf"), float("-inf")):
            return {"kind": "invalid", "value": None}
        return {"kind": "value",
                "value": str(_capped(int(value)))}
    if type(value) is str and len(value) <= 64:
        try:
            return {"kind": "value",
                    "value": str(_capped(int(value)))}
        except ValueError:
            return {"kind": "invalid", "value": None}
    return {"kind": "invalid", "value": None}


def _bound(value):
    """Caller bound (max_limit/max_offset): exact int only."""
    if type(value) is not int:
        raise ValueError("pagination bound must be int")
    return _capped(value)


# Deterministic-verdict memo (database-b8d47f4973ec): every
# history read re-ran the clamp_offset TS judgement over IPC
# (offset=0 included) and load_page ran clamp_limit+clamp_offset
# IPCs per read; the 20-concurrent mount serialised behind
# them (p95 1906.7/2000ms, run 53278092635). The verdict is a
# pure function of (method, exact fact params) -- items never
# cross IPC, paginate facts carry items_len/total only.
# Memoise by (client identity, method, frozen params);
# resolving the client first keeps core-unavailable
# fail-closed (a dead/swapped client never serves a cached
# verdict, same pattern as session_lifecycle), failures are
# never cached, the client ref is held so its id cannot be
# reused, and verdicts are copied in/out so a caller cannot
# poison the cache. Bounded; clear-on-full.
_VERDICT_CACHE: dict = {}
_VERDICT_CACHE_MAX = 512


def _freeze_params(value):
    if value is None or type(value) in (str, int, bool):
        return value
    if type(value) is dict:
        frozen = []
        for key, item in value.items():
            if type(key) is not str:
                return None
            frozen_item = _freeze_params(item)
            if frozen_item is None and item is not None:
                return None
            frozen.append((key, frozen_item))
        return tuple(sorted(frozen))
    return None


def _judge(method, params):
    from src.dual_engine.pagination_judgement import (
        default_client, judge)

    client = default_client()
    frozen = _freeze_params(params)
    cache_key = None
    if frozen is not None and type(method) is str:
        cache_key = (id(client), method, frozen)
        entry = _VERDICT_CACHE.get(cache_key)
        if entry is not None:
            return dict(entry[1])
    verdict = judge(method, "global_legacy", params)
    if cache_key is not None and type(verdict) is dict and all(
            item is None or type(item) in (str, int, bool)
            for item in verdict.values()):
        if len(_VERDICT_CACHE) >= _VERDICT_CACHE_MAX:
            _VERDICT_CACHE.clear()
        _VERDICT_CACHE[cache_key] = (client, dict(verdict))
    return verdict


def _int_verdict(verdict, key, lo=None, hi=None):
    value = verdict.get(key) if type(verdict) is dict else None
    if (type(value) is str and len(value) <= 19
            and value.lstrip("-").isdigit()):
        number = int(value)
        if lo is not None and number < lo:
            raise ValueError(f"pagination verdict {key} range")
        if hi is not None and number > hi:
            raise ValueError(f"pagination verdict {key} range")
        return number
    raise ValueError(f"pagination verdict missing {key}")


def _bool_verdict(verdict, key):
    value = verdict.get(key) if type(verdict) is dict else None
    if type(value) is not bool:
        raise ValueError(f"pagination verdict missing {key}")
    return value


def clamp_limit(limit=None, *, default=DEFAULT_LIMIT, max_limit=MAX_LIMIT):
    """limit 归一到 [1, max_limit]；None/畸形回落 default（再钳制）。"""
    try:
        bound = _bound(max_limit)
        verdict = _judge("clamp_limit", {
            "limit": _fact(limit), "default": _fact(default),
            "max_limit": str(bound)})
        return _int_verdict(verdict, "limit", 1, max(1, bound))
    except Exception:
        # 核心不可用/判定畸形：1 条 fail-closed，不无界。
        # max_limit 畸形照旧抛（调用方传的都是字面量）：
        _bound(max_limit)
        return 1


def clamp_offset(offset=0, *, max_offset=MAX_OFFSET):
    """offset 归一到 [0, max_offset]；畸形回落 0。"""
    try:
        bound = _bound(max_offset)
        verdict = _judge("clamp_offset", {
            "offset": _fact(offset),
            "max_offset": str(bound)})
        return _int_verdict(verdict, "offset", 0, max(0, bound))
    except Exception:
        _bound(max_offset)
        return 0


def clamp_page(limit=None, offset=0, *, default_limit=DEFAULT_LIMIT,
               max_limit=MAX_LIMIT, max_offset=MAX_OFFSET):
    try:
        limit_bound = _bound(max_limit)
        offset_bound = _bound(max_offset)
        verdict = _judge("clamp_page", {
            "limit": _fact(limit), "offset": _fact(offset),
            "default": _fact(default_limit),
            "max_limit": str(limit_bound),
            "max_offset": str(offset_bound)})
        return (_int_verdict(verdict, "limit", 1,
                             max(1, limit_bound)),
                _int_verdict(verdict, "offset", 0,
                             max(0, offset_bound)))
    except Exception:
        _bound(max_limit)
        _bound(max_offset)
        return (1, 0)


def paginate(items, limit=None, offset=0, total=None):
    """items 为全量或已分页切片；total 缺省取 len(items)（全量时）。

    元判定（total/has_more/next_offset/truncated/page 范围）
    在 TS 核心；核心不可用抛 RuntimeError 明示，不静默截断。
    """
    # page-check: bare string char-split / None crash; only a
    # real sequence of items pages.  query-check-c: dict keys
    # are not rows and a generator materialises unbounded;
    # exact list/tuple only.
    if type(items) not in (list, tuple):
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
        # Verdict refill judged against staged facts
        # (query-check-c): a tampered verdict never refills a
        # negative/wrapping slice or an unbounded page.
        limit_v = _int_verdict(verdict, "limit", 1, MAX_LIMIT)
        offset_v = _int_verdict(verdict, "offset", 0, MAX_OFFSET)
        total_v = _int_verdict(verdict, "total", 0, _FACT_CAP)
        page_start = _int_verdict(verdict, "page_start",
                                  0, len(items))
        page_len = _int_verdict(
            verdict, "page_len", 0,
            min(limit_v, len(items) - page_start))
        has_more = _bool_verdict(verdict, "has_more")
        if has_more != (offset_v + page_len < total_v):
            raise ValueError("pagination verdict has_more")
        if _bool_verdict(verdict, "truncated") != has_more:
            raise ValueError("pagination verdict truncated")
        next_offset = verdict.get("next_offset")
        if has_more:
            expect = offset_v + (page_len or limit_v)
            if _int_verdict(verdict, "next_offset") != expect:
                raise ValueError("pagination verdict next_offset")
            next_offset = expect
        elif next_offset is not None:
            raise ValueError("pagination verdict next_offset")
        return {
            "items": items[page_start:page_start + page_len],
            "total": total_v,
            "limit": limit_v,
            "offset": offset_v,
            "has_more": has_more,
            "next_offset": next_offset,
            "truncated": has_more,
        }
    except Exception as exc:
        raise RuntimeError(
            "pagination core unavailable: "
            f"{type(exc).__name__}") from exc
