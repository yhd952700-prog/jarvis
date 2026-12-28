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

import math as _math
import queue as _queue
from typing import Any, Optional

MAX_POOL_WORKERS = 32


class BoundedDropOldestQueue(_queue.Queue):
    """有界 UI 事件队列：满时丢最旧、留最新，生产者永不阻塞。

    桌面/修复面板事件（status/tray_state 等）是最新态覆盖语义，
    消费端停摆时无界攒积只吃内存；丢最旧保最新与 voice inbox
    同口径。maxsize<=0 读 256，绝不无界。
    """

    def __init__(self, maxsize: int = 256):
        # queue-check d: maxsize judged in queue_value sole
        # authority; int() coercion cast True->1/"5"->5/10^9
        # unbounded and evil __int__ crashed with its secret.
        from src.common.queue_value import judged_queue_maxsize

        self._bounded_maxsize = judged_queue_maxsize(
            maxsize, default=256)
        super().__init__(maxsize=self._bounded_maxsize)

    def put(self, item, block=True, timeout=None):  # noqa: ARG002
        # Tampered maxsize (0=unbounded in stdlib, "x"=crash)
        # repaired to the judged bound; retries bounded so a
        # broken queue never spins the producer forever.
        from src.common.queue_value import drop_oldest_put

        drop_oldest_put(
            lambda it: _queue.Queue.put(self, it, block=False),
            lambda: _queue.Queue.get(self, block=False),
            item, queue_obj=self,
            expected_maxsize=getattr(self, "_bounded_maxsize", 256))

    def put_nowait(self, item):
        self.put(item)


def bounded_workers(value, *, default: int = 4,
                    cap: int = MAX_POOL_WORKERS) -> int:
    # 探针：cap/default 只认有界真整数（pool-check 2026-12-27：
    # 容器/inf/<=0 的 cap/default 曾崩或铸无界池）；垃圾 fail-closed 1。
    # pool-check-c: exact types only -- an evil int/float subclass
    # __int__ hook crashed the judgement with its secret, and
    # int() coerced shadow spellings ("５"/"+5") into a count.
    if type(cap) is not int or type(default) is not int:
        return 1
    # Non-finite worker count is not a missing/garbage config that
    # may fall back to default: inf asks for an unbounded pool, so
    # fail closed to 1 (pool-check). NaN likewise never defaults.
    if type(value) is float and not _math.isfinite(value):
        return 1
    cap_int, default_int = cap, default
    if cap_int < 1 or default_int < 1:
        return 1
    cap_fact = str(cap_int)
    default_fact = str(default_int)
    if value is None:
        kind, workers_fact = "none", None
    elif type(value) is bool:
        kind, workers_fact = "bool", None
    elif type(value) is int:
        kind, workers_fact = "value", str(value)
    elif type(value) is float:
        kind, workers_fact = "value", str(int(value))
    elif type(value) is str and len(value) <= 18 and (
            value.isascii()
            and value[1 if value.startswith("-") else 0:].isdigit()
            and (value.lstrip("-") == "0"
                 or not value.lstrip("-").startswith("0"))):
        kind, workers_fact = "value", value
    else:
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
        workers = verdict.get("workers") if isinstance(verdict, dict) else None
        # 篡改 verdict 超 cap 曾铸无界池；只认 [1, cap] 内判定。
        if isinstance(workers, str) and workers.isdigit() \
                and len(workers) <= 18 \
                and 1 <= int(workers) <= cap_int:
            return int(workers)
    except Exception:
        pass
    # 核心不可用/判定畸形：1 个 worker fail-closed，不无界。
    return 1


# --- pool-check 2026-12-27: contract envelope shapes ---
# Judged in this sole authority, delegating failure_value;
# no second copy. Garbage never rides IPC / errors.


def judged_pool_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_pool_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_pool_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def pool_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts
