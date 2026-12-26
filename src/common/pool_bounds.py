"""线程池 worker 数有界口径（唯一权威）。

调用方/配置/env 给出的 max_workers/max_parallel 不得原样进
ThreadPoolExecutor：天文数字会尝试拉起海量线程（内存/句柄耗尽），
0/负数则直接崩。统一钳到 [1, cap]，畸形值回落 default。

判定唯一权威是 TS 核心 ``pool.bounds``
（sidecar/src/pool-bounds-judgement.ts，双引擎 322 批 A）：
钳制、0 哨兵回落、负数钳 1、default 有界全归 TS；本模块只
提取 typed facts（value 类别 + int() 转换后的十进制串，
大整数经 TS BigInt 保持精确）。核心不可用回 1 个 worker
fail-closed，绝不本地编造无界判定。此前 Python 判定已删。

生产调用方：ai/employee、ai/goal_task_graph、
kernels/execution、knowledge/ingest_jobs。
"""
from __future__ import annotations

MAX_POOL_WORKERS = 32


def bounded_workers(value, *, default: int = 4,
                    cap: int = MAX_POOL_WORKERS) -> int:
    # 探针：cap/default 的 int() 转换与旧口径一致（畸形照旧抛，
    # 调用方传的都是字面量）；判定（钳制/回落）在 TS。
    cap_fact = str(int(cap))
    default_fact = str(int(default))
    if value is None:
        kind, workers_fact = "none", None
    elif isinstance(value, bool):
        kind, workers_fact = "bool", None
    else:
        try:
            workers_fact = str(int(value))
            kind = "value"
        except (TypeError, ValueError):
            kind, workers_fact = "invalid", None
    try:
        from src.dual_engine.pool_bounds_judgement import judge

        facts = {"kind": kind, "workers": workers_fact,
                 "default": default_fact, "cap": cap_fact}
        try:
            verdict = judge("bound", "global_legacy", facts)
        except Exception as exc:
            # 纯判定幂等：sidecar 瞬时不可用重试一次，持续
            # 不可用仍回 1 fail-closed（CI 负载实测误钳 1）。
            if type(exc).__name__ != "SidecarUnavailableError":
                raise
            import time

            time.sleep(0.2)
            verdict = judge("bound", "global_legacy", facts)
        workers = verdict.get("workers")
        if isinstance(workers, str) and workers.isdigit() \
                and int(workers) >= 1:
            return int(workers)
    except Exception:
        pass
    # 核心不可用/判定畸形：1 个 worker fail-closed，不无界。
    return 1
