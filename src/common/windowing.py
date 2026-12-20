"""滑动窗口唯一权威单出口（委托 more-itertools ``windowed``）。

全球扩展第二十七批分片 B 真替换：此前三处手写 range 步进 +
切片滑动窗口——``src.evaluation.metrics._ngrams``、
``src.gateway.skill_draft_auto.evidence_shingles`` 字符 3-gram、
``src.pipelines.aggregation.WindowedAggregator`` sliding 窗口
（第二十四批分片 A chunking 登记的 sliding 维持面本批收口）。
探针实测旧缺陷：n-gram ``n=0`` 计数空元组、``n=-1`` 混形
元组、``n=True`` 静默按 1；sliding ``window_size=0/-2`` 造
空窗/超尺寸错窗、``slide=0`` 经 ``or`` 静默改 1、``slide=-1``
静默零窗——配置错误被编造成看似正常的聚合结果（fail-open）。

现滑动窗口委托 more-itertools（MIT，锁 11.2.1，pyproject 直接
声明已在位，第二十四批分片 A 分批切片面同底座）``windowed``
为唯一权威，本模块只做产品契约外壳：

- 窗口大小与步长须正整数（bool/float/字符串/零/负一律
  :class:`WindowingError`，且在调用点即时抛，不等迭代）。
- 只产完整窗口：more-itertools ``windowed`` 对短输入以
  fillvalue 填充，本出口以唯一哨兵填充并抑制不完整窗口，
  保三面既有契约（尾部不足一窗不产出、绝不填充猜测）；
  元素本身为 ``None`` 的完整窗口照常产出。
- 输入须可迭代序列：字符串按字符窗口（shingle 面契约）；
  None/bytes/bytearray/映射/非可迭代一律
  :class:`WindowingError`（bytes 迭代得整数、映射迭代得键，
  语义不一，fail-closed 不猜）。生成器输入可流式产窗。
- more-itertools 延迟导入保冷启动；缺失直接 ``ImportError``，
  绝不回落手写切片（回落即第二权威）。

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


def _positive_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise WindowingError(f"{label}须正整数：{value!r}")
    return value


def sliding_windows(
    items: Iterable[Any], size: Any, *, step: Any = 1
) -> Iterator[Tuple[Any, ...]]:
    """把 ``items`` 切成步长 ``step`` 的完整滑动窗口元组。

    校验在调用点即时完成（不延迟到迭代），窗口生成委托
    more-itertools ``windowed`` 流式产出；不足一窗的尾部
    不产出（不填充）。
    """
    size = _positive_int(size, "窗口大小")
    step = _positive_int(step, "窗口步长")
    if items is None or isinstance(items, (bytes, bytearray, dict)):
        raise WindowingError(f"窗口输入不是序列：{type(items).__name__}")
    try:
        iterator = iter(items)
    except TypeError:
        raise WindowingError(
            f"窗口输入不可迭代：{type(items).__name__}"
        ) from None

    from more_itertools import windowed

    def _complete() -> Iterator[Tuple[Any, ...]]:
        for window in windowed(iterator, size, fillvalue=_SENTINEL, step=step):
            if any(item is _SENTINEL for item in window):
                continue
            yield window

    return _complete()
