"""分批切片唯一权威单出口（判定 TS、执行 more-itertools）。

全球扩展第二十四批分片 A 真替换四处手写分批；
双引擎 240A 把判定束搬 TS 唯一权威
``sidecar/src/chunking-judgement.ts``（IPC
``batch.chunked``，global_legacy 信封，Paperclip MIT
validator 判定形，上游不复制，enterprise/ee 不碰）：
批大小正整数门（bool/float/字符串/零/负拒绝）、
输入种类门（None/字符串/bytes/bytearray 拒绝、
映射按键分批）、可迭代门、空集零批末批可短顺序
不变、校验在调用点即时完成不等迭代。此前 Python
判定已删，本模块只做旧序分阶段探针薄适配：
size→items→iter→plan，typed facts 进 IPC（种类/
小于一布尔/探针错误源、size 整数串），元素原文/
文本/记录不进 IPC 本地回填；分批委托
more-itertools（MIT，锁 11.2.1）``chunked`` 流式
执行留 Python 探针，生成器输入可流式分批。核心
不可用 fail-closed 上抛，绝不本地编造判定、绝不
回落手写切片（回落即第二权威）；more-itertools
缺失直接 ``ImportError``。

生产调用方：kernels/audit 幂等 IN 查询分批、
knowledge/local_embedding 嵌入批、pipelines/sinks
DatabaseSink.write_batch、pipelines/aggregation
tumbling 窗口。

不入本出口的同形面（语义不同，维持登记）：voice/
session PCM ndarray 分帧（迭代 ndarray 得标量、
dtype 语义不同）、merkle 成对哈希与 shell 分段/
连接符成对步进。aggregation sliding 重叠窗口在
src/common/windowing.py。
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, List

__all__ = ["ChunkingError", "chunked_batches"]


class ChunkingError(ValueError):
    """分批契约非法（fail-closed）。"""


def _judge(params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.chunking_judgement import (
        GLOBAL_SPACE,
        judge,
    )

    verdict = judge("chunking", GLOBAL_SPACE, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"batch chunking probe {source} failed "
            "without a captured error")
    return verdict


def chunked_batches(items: Iterable[Any], size: Any) -> Iterator[List[Any]]:
    """把 ``items`` 按 ``size`` 切成连续批次（末批可短，空集零批）。

    校验在调用点即时完成（不延迟到迭代），分批本身委托
    more-itertools ``chunked`` 流式产出。
    """
    if isinstance(size, bool):
        kind = "bool"
    elif isinstance(size, int):
        kind = "int"
    else:
        kind = "other"
    errors: dict[str, BaseException] = {}
    lt_one: Any = None
    if kind == "int":
        try:
            lt_one = bool(size < 1)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["size_probe"] = exc
    verdict = _judge(
        {"phase": "size", "kind": kind, "lt_one": lt_one,
         "error_source": "size_probe" if errors else None},
        errors)
    if verdict.get("action") == "raise_size":
        raise ChunkingError(f"批大小须正整数："
                            f"{size if type(size) is int and abs(size) < 10**18 else type(size).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            f"batch chunking size verdict unexpected: "
            f"{verdict.get('action')!r}")
    if items is None:
        items_kind = "none"
    elif isinstance(items, str):
        items_kind = "str"
    elif isinstance(items, bytes):
        items_kind = "bytes"
    elif isinstance(items, bytearray):
        items_kind = "bytearray"
    else:
        items_kind = "other"
    verdict = _judge({"phase": "items", "kind": items_kind}, {})
    if verdict.get("action") == "raise_items":
        raise ChunkingError(
            f"分批输入不是记录序列：{type(items).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            "batch chunking items verdict unexpected: "
            f"{verdict.get('action')!r}")
    from src.common.chunking_value import MAX_BATCH_SIZE

    if kind == "int" and size > MAX_BATCH_SIZE:
        raise ChunkingError(f"批大小超出可执行上限：{size!r}")
    errors = {}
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
        raise ChunkingError(
            f"分批输入不可迭代：{type(items).__name__}")
    if verdict.get("action") != "continue":
        raise TypeError(
            "batch chunking iter verdict unexpected: "
            f"{verdict.get('action')!r}")

    from more_itertools import chunked

    verdict = _judge(
        {"phase": "plan", "size": int.__repr__(size)},
        {})
    if verdict.get("action") != "plan":
        raise TypeError(
            "batch chunking plan verdict unexpected: "
            f"{verdict.get('action')!r}")
    return chunked(iterator, size)
