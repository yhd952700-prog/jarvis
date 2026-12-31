"""滑动窗口唯一权威单出口（判定 TS、执行 more-itertools）。

全球扩展第二十七批分片 B 真替换三处手写滑动窗口；
双引擎 239A 把判定束搬 TS 唯一权威
``sidecar/src/windowing-judgement.ts``（IPC
``window.sliding``，global_legacy 信封，Paperclip MIT
validator 判定形，上游不复制，enterprise/ee 不碰）：
窗口大小/步长正整数门（bool/float/字符串/零/负拒绝）、
输入种类门（None/bytes/bytearray/映射拒绝、字符串按
字符窗口）、可迭代门、只产完整窗口（尾部不足一窗不
产出、绝不填充猜测；元素为 None 的完整窗口照常产出）、
校验在调用点即时完成不等迭代。此前 Python 判定已删，
本模块只做旧序分阶段探针薄适配：size→step→items→
iter→plan，typed facts 进 IPC（种类/小于一布尔/探针
错误源、size/step 整数串），元素原文/文本/记录不进
IPC 本地回填；窗口生成委托 more-itertools（MIT，锁
11.2.1）``windowed`` 流式执行留 Python 探针，生成器
输入可流式产窗。核心不可用 fail-closed 上抛，绝不
本地编造判定、绝不回落手写切片（回落即第二权威）；
more-itertools 缺失直接 ``ImportError``。

生产调用方：gateway/skill_draft_auto 字符 shingle、
pipelines/aggregation sliding 聚合，冷路径。

不入本出口的同形面（语义不同，维持登记）：aggregation
MovingAverageAggregator（逐记录产出 + min_periods 部分窗口 +
跳过非数值对齐）、knowledge/vector_store CJK bigram（检索
分词面、索引兼容）、merkle 成对哈希与 shell 分段成对步进。
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, Tuple

__all__ = ["WindowingError", "sliding_windows"]

_SENTINEL = object()


class WindowingError(ValueError):
    """滑动窗口契约非法（fail-closed）。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.windowing_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("windowing", GLOBAL_SPACE, params)
    # window-check-b: backfill judged against staged facts --
    # a tampered continue/plan or extra keys never ride.
    from src.common.window_value import windowing_verdict_or_none
    verdict = windowing_verdict_or_none(verdict, params)
    if verdict is None:
        raise TypeError(
            "sliding window verdict malformed")
    if verdict.get("action") == "raise":
        source = verdict.get("source")
        if isinstance(source, str) and source in errors:
            raise errors[source]
        raise TypeError(
            "sliding window probe failed "
            "without a captured error")
    return verdict


def _positive_int(value: Any, phase: str, label: str) -> int:
    # Exact types only: an int subclass __lt__ hook must
    # never run (it threw its secret) -- subclasses are
    # "other" and the TS gate refuses them.
    if type(value) is bool:
        kind = "bool"
    elif type(value) is int:
        kind = "int"
    else:
        kind = "other"
    errors: dict[str, BaseException] = {}
    lt_one: Any = value < 1 if kind == "int" else None
    verdict = _judge(
        {"phase": phase, "kind": kind, "lt_one": lt_one,
         "error_source": f"{phase}_probe" if errors else None},
        errors)
    if verdict.get("action") == f"raise_{phase}":
        raise WindowingError(f"{label}须正整数")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"sliding window {phase} verdict unexpected")
    return value


def sliding_windows(
    items: Iterable[Any], size: Any, *, step: Any = 1
) -> Iterator[Tuple[Any, ...]]:
    """把 ``items`` 切成步长 ``step`` 的完整滑动窗口元组。

    校验在调用点即时完成（不延迟到迭代），窗口生成委托
    more-itertools ``windowed`` 流式产出；不足一窗的尾部
    不产出（不填充）。
    """
    size = _positive_int(size, "size", "窗口大小")
    step = _positive_int(step, "step", "窗口步长")
    if items is None:
        kind = "none"
    elif isinstance(items, bytes):
        kind = "bytes"
    elif isinstance(items, bytearray):
        kind = "bytearray"
    elif isinstance(items, dict):
        kind = "dict"
    else:
        kind = "other"
    verdict = _judge({"phase": "items", "kind": kind}, {})
    if verdict.get("action") == "raise_items":
        raise WindowingError(
            f"窗口输入不是序列：{type(items).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            "sliding window items verdict unexpected")
    errors: dict[str, BaseException] = {}
    iterator: Any = None
    outcome = "ok"
    try:
        iterator = iter(items)
    except TypeError:
        outcome = "type_error"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        outcome = "error"
        errors["iter_probe"] = exc
    verdict = _judge(
        {"phase": "iter", "outcome": outcome,
         "error_source": "iter_probe" if errors else None},
        errors)
    if verdict.get("action") == "raise_not_iterable":
        raise WindowingError(
            f"窗口输入不可迭代：{type(items).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            "sliding window iter verdict unexpected")

    from more_itertools import windowed

    verdict = _judge(
        {"phase": "plan",
         "size": int.__repr__(size), "step": int.__repr__(step)},
        {})
    if verdict.get("action") != "plan":
        raise TypeError(
            "sliding window plan verdict unexpected")
    complete_only = verdict.get("complete_only") is True

    def _complete() -> Iterator[Tuple[Any, ...]]:
        for window in windowed(iterator, size, fillvalue=_SENTINEL, step=step):
            if complete_only and any(
                    item is _SENTINEL for item in window):
                continue
            yield window

    return _complete()
