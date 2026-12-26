"""Provider 真实 token 用量的进程内计量器。

为什么需要这一层
----------------
账本（``src.gateway.account_usage``）只负责"写一行"，但它此前拿到的是
``len(text) // 4`` 的估算值：请求侧用的是用户这一句话，响应侧用的是最终
回复。两者都忽略了 system prompt、历史、工具轮次，也永远不可能等于
provider 返回的 ``usage``。现在回退估算统一走
``src.ai.context_budget.estimate_tokens``（中文按字、ASCII 按 4 字符），
不再保留第二套口径。估算值被标了 ``estimated=1``，但"估算"和
"provider 亲口告诉我们"是两回事。

这一层把 provider 的真实 usage 汇总到**当前记账作用域**：

* 对话：一轮（可能含多次工具调用）= 一个 meter = 账本一行；
* 派活/Goal：一次目标执行 = 一个 meter，按任务 label 再拆分；
* provider 只在**拿到真实 usage** 时调用 :func:`report_usage`；
  拿不到（如 MockProvider）就什么都不报，账本回退到估算并继续标
  ``estimated=1``——绝不把估算伪装成真实。

线程传播
--------
``ContextVar`` 只在同线程/同协程内自动继承。以下三处显式复制上下文：

* ``llm_support.generate_with_timeout``（模型调用超时线程）
* ``ai/tools/executor.py``（工具执行线程）
* ``goal_task_graph.execute_graph``（任务并行线程池）

复制的是同一个 ``UsageMeter`` 实例（对象内部有锁），所以子线程的
``report_usage`` 会累加到父作用域，不会丢段。
"""

from __future__ import annotations

import contextvars
import threading
from contextlib import contextmanager
from typing import Any, Dict, Iterator, Optional

_CURRENT: contextvars.ContextVar[Optional["UsageMeter"]] = contextvars.ContextVar(
    "jarvis_usage_meter", default=None
)
_LABEL: contextvars.ContextVar[str] = contextvars.ContextVar(
    "jarvis_usage_label", default=""
)

#: 没有 task label 的模型调用（例如目标拆解、总结）归到这个键。
PLANNING_LABEL = "__planning__"


class UsageMeter:
    """线程安全的一次记账作用域。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tokens_in = 0
        self._tokens_out = 0
        # S3-5 四元记账：缓存读 / 缓存写 token（厂商 usage 实际返回才记，
        # 无返回记 0，绝不估算）。``tokens_in`` 保持「总输入」口径（含
        # 缓存读+写），未缓存输入 = tokens_in - read - write。
        self._tokens_cache_read = 0
        self._tokens_cache_write = 0
        self._calls = 0
        self._model = ""
        # S3-3 推理深度 plumbing 的记账面：本作用域内带深度参数的调用数与
        # 最近一次的标签（如 ``openai:reasoning_effort=high``）。与 token
        # 累加分开记——深度参数在请求发出时就确定，不依赖响应 usage 是否
        # 拿得到（拿不到 usage 的调用同样要能分辨它带没带深度参数）。
        self._reasoning = ""
        self._reasoning_calls = 0
        self._by_label: Dict[str, Dict[str, Any]] = {}

    def note_reasoning(self, label: str) -> None:
        """记一次「带了深度参数」的调用（provider 构造请求体时调用）。"""
        from src.common.usage_value import (
            MAX_USAGE_REASONING_CHARS, usage_label_or_none)

        text = usage_label_or_none(
            label, MAX_USAGE_REASONING_CHARS)
        if not text:
            return
        with self._lock:
            self._reasoning = text
            self._reasoning_calls += 1

    def add(
        self,
        model: str,
        tokens_in: int,
        tokens_out: int,
        label: Optional[str] = None,
        *,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> None:
        from src.common.count_value import nonneg_int

        from src.common.usage_value import (
            MAX_USAGE_ID_CHARS, MAX_USAGE_MODEL_CHARS,
            cache_within_input, usage_label_or_none)

        tokens_in = nonneg_int(tokens_in)
        tokens_out = nonneg_int(tokens_out)
        # Cache legs together never exceed total input
        # (uncached = in - read - write must not go negative).
        cache_read, cache_write = cache_within_input(
            tokens_in, nonneg_int(cache_read),
            nonneg_int(cache_write))
        if tokens_in == 0 and tokens_out == 0:
            return
        # Garbage/overlong model/label never str()-ify into
        # the ledger; label cardinality is bounded so a
        # runaway caller cannot grow buckets without limit.
        model_label = usage_label_or_none(
            model, MAX_USAGE_MODEL_CHARS) or ""
        key = usage_label_or_none(
            label, MAX_USAGE_ID_CHARS) or PLANNING_LABEL
        if (key not in self._by_label
                and len(self._by_label) >= 1000):
            key = PLANNING_LABEL
        with self._lock:
            self._tokens_in += tokens_in
            self._tokens_out += tokens_out
            self._tokens_cache_read += cache_read
            self._tokens_cache_write += cache_write
            self._calls += 1
            if model_label:
                self._model = model_label
            bucket = self._by_label.setdefault(
                key,
                {
                    "tokens_in": 0,
                    "tokens_out": 0,
                    "tokens_cache_read": 0,
                    "tokens_cache_write": 0,
                    "calls": 0,
                    "model": "",
                },
            )
            bucket["tokens_in"] += tokens_in
            bucket["tokens_out"] += tokens_out
            bucket["tokens_cache_read"] += cache_read
            bucket["tokens_cache_write"] += cache_write
            bucket["calls"] += 1
            if model_label:
                bucket["model"] = model_label

    def snapshot(self) -> Dict[str, Any]:
        """返回可直接落账的汇总（``reported`` 表示至少一次真实 usage）。"""
        with self._lock:
            total_tokens = self._tokens_in + self._tokens_out
            return {
                "tokens_in": self._tokens_in,
                "tokens_out": self._tokens_out,
                "tokens_cache_read": self._tokens_cache_read,
                "tokens_cache_write": self._tokens_cache_write,
                "total_tokens": total_tokens,
                "calls": self._calls,
                "model": self._model,
                "reasoning": self._reasoning,
                "reasoning_calls": self._reasoning_calls,
                "reported": self._calls > 0,
                "by_label": {
                    key: dict(value) for key, value in self._by_label.items()
                },
            }


def current_meter() -> Optional[UsageMeter]:
    return _CURRENT.get()


@contextmanager
def meter_scope() -> Iterator[UsageMeter]:
    """新开一个记账作用域；退出后 provider 上报自动失效。

    注意：``ContextVar`` 的 token 只能在**同一个 context** 里 reset。
    Starlette 的同步流式生成器会在每次 ``next()`` 时切换 context，所以
    流式路径不要用这个长生命周期作用域，改用 :func:`use_meter` 逐次包住
    ``next()``。
    """
    meter = UsageMeter()
    token = _CURRENT.set(meter)
    try:
        yield meter
    finally:
        _CURRENT.reset(token)


@contextmanager
def use_meter(meter: Optional[UsageMeter]) -> Iterator[None]:
    """把**已有** meter 临时挂到当前 context（进出必须在同一 context）。"""
    if meter is None:
        yield
        return
    token = _CURRENT.set(meter)
    try:
        yield
    finally:
        _CURRENT.reset(token)


@contextmanager
def label_scope(label: str) -> Iterator[None]:
    """给范围内的模型调用打任务标签（用于按任务/员工拆分用量）。"""
    from src.common.usage_value import (
        MAX_USAGE_ID_CHARS, usage_label_or_none)

    token = _LABEL.set(
        usage_label_or_none(label, MAX_USAGE_ID_CHARS) or "")
    try:
        yield
    finally:
        _LABEL.reset(token)


def report_usage(
    model: str,
    tokens_in: int,
    tokens_out: int,
    *,
    cache_read: int = 0,
    cache_write: int = 0,
) -> None:
    """provider 拿到真实 usage 后调用；无作用域时静默丢弃（不造账）。

    ``cache_read`` / ``cache_write`` 只接受厂商 usage 实际返回的数字；
    厂商没返回缓存字段时调用方传 0（缺省），绝不用估算填充。
    """
    meter = _CURRENT.get()
    if meter is None:
        return
    meter.add(
        model,
        tokens_in,
        tokens_out,
        _LABEL.get(),
        cache_read=cache_read,
        cache_write=cache_write,
    )


def report_reasoning(label: str) -> None:
    """provider 带上深度参数发出请求时调用；无作用域时静默丢弃。"""
    meter = _CURRENT.get()
    if meter is None:
        return
    meter.note_reasoning(label)


def snapshot(meter: Optional[UsageMeter] = None) -> Dict[str, Any]:
    """取当前（或指定）作用域的汇总；没有作用域时返回空账。"""
    target = meter or _CURRENT.get()
    if target is None:
        return {
            "tokens_in": 0,
            "tokens_out": 0,
            "tokens_cache_read": 0,
            "tokens_cache_write": 0,
            "total_tokens": 0,
            "calls": 0,
            "model": "",
            "reasoning": "",
            "reasoning_calls": 0,
            "reported": False,
            "by_label": {},
        }
    return target.snapshot()


__all__ = [
    "PLANNING_LABEL",
    "UsageMeter",
    "current_meter",
    "label_scope",
    "meter_scope",
    "report_reasoning",
    "report_usage",
    "snapshot",
    "use_meter",
]
