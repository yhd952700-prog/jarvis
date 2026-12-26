"""线程池 worker 数有界口径（唯一权威）。

调用方/配置/env 给出的 max_workers/max_parallel 不得原样进
ThreadPoolExecutor：天文数字会尝试拉起海量线程（内存/句柄耗尽），
0/负数则直接崩。统一钳到 [1, cap]，畸形值回落 default。
"""
from __future__ import annotations

MAX_POOL_WORKERS = 32


def bounded_workers(value, *, default: int = 4, cap: int = MAX_POOL_WORKERS) -> int:
    cap = max(1, int(cap))
    fallback = min(cap, max(1, int(default)))
    if value is None or isinstance(value, bool):
        return fallback
    try:
        workers = int(value)
    except (TypeError, ValueError):
        return fallback
    if workers <= 0:
        # 0 是旧口径「未指定」哨兵（max_workers or len(...)），回落 default；
        # 负数是畸形配置，钳到 1 不崩。
        return fallback if workers == 0 else 1
    return min(cap, workers)
