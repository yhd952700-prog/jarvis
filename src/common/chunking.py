"""分批切片唯一权威单出口（委托 more-itertools ``chunked``）。

全球扩展第二十四批分片 A 真替换：此前四处手写
range 步进 + 切片分批——``src.kernels.audit`` 幂等
IN 查询 500 分批、``src.knowledge.local_embedding`` 嵌入批、
``src.pipelines.sinks`` DatabaseSink.write_batch、
``src.pipelines.aggregation`` tumbling 窗口。探针实测旧缺陷：负
batch_size/window_size 时 range 步长为负静默零批（记录静默丢失、
聚合静默空结果，fail-open）、零步长裸 ``ValueError``、bool 步长
静默按 1 分批。more-itertools 自身对 size=0 亦静默回空，故外壳
先行校验。

现分批委托 more-itertools（MIT，锁 11.2.1，requirements/uv.lock
在册，此前传递依赖 used:no）``chunked`` 为唯一权威，本模块只做
产品契约外壳：

- 批大小须正整数（bool/float/字符串/零/负一律
  :class:`ChunkingError`，且在调用点即时抛，不等迭代——配置错误
  必须响，绝不静默零批丢记录）。
- 输入须可迭代的记录序列：None/字符串/bytes/bytearray/非可迭代
  一律 :class:`ChunkingError`（字符串旧切片回子串、chunked 回字符
  列表，语义不一，fail-closed 不猜）。
- 空集零批、末批可短、顺序不变（四面既有契约）；生成器输入亦可
  （旧面须 len，chunked 流式分批为等价扩面）。
- more-itertools 延迟导入保冷启动；缺失直接 ``ImportError``，绝不
  回落手写切片（回落即第二权威）。

不入本出口的同形面（语义不同，维持登记）：voice/session PCM
ndarray 分帧（迭代 ndarray 得标量、dtype 语义不同）、merkle
成对哈希与 shell 分段/连接符成对步进。aggregation sliding
重叠窗口已于第二十七批分片 B 收口至 src/common/windowing.py
（more-itertools windowed 滑动窗口唯一权威）。
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, List

__all__ = ["ChunkingError", "chunked_batches"]


class ChunkingError(ValueError):
    """分批契约非法（fail-closed）。"""


def chunked_batches(items: Iterable[Any], size: Any) -> Iterator[List[Any]]:
    """把 ``items`` 按 ``size`` 切成连续批次（末批可短，空集零批）。

    校验在调用点即时完成（不延迟到迭代），分批本身委托
    more-itertools ``chunked`` 流式产出。
    """
    if isinstance(size, bool) or not isinstance(size, int) or size < 1:
        raise ChunkingError(f"批大小须正整数：{size!r}")
    if items is None or isinstance(items, (str, bytes, bytearray)):
        raise ChunkingError(f"分批输入不是记录序列：{type(items).__name__}")
    try:
        iterator = iter(items)
    except TypeError:
        raise ChunkingError(
            f"分批输入不可迭代：{type(items).__name__}"
        ) from None

    from more_itertools import chunked

    return chunked(iterator, size)
