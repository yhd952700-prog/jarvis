"""more-itertools 分批切片唯一权威等价/负测（全球扩展第二十四批分片 A）。

旧面四处手写 ``range(0, len(x), n)`` + 切片分批：kernels/audit 幂等
IN 查询 500 分批、knowledge/local_embedding 嵌入批、pipelines/sinks
DatabaseSink.write_batch、pipelines/aggregation tumbling 窗口。探针
实测旧缺陷：负 batch_size/window_size 时 range 步长为负静默零批
（记录静默丢失、聚合静默空结果，fail-open）、零步长裸 ValueError、
bool 步长静默按 1。现委托 more-itertools ``chunked``（MIT，锁
11.2.1）为唯一权威，src/common/chunking.py 单出口 fail-closed。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.common.chunking import ChunkingError, chunked_batches

ROOT = Path(__file__).resolve().parents[1]


def _old_batches(items, size):
    return [items[i : i + size] for i in range(0, len(items), size)]


@pytest.mark.parametrize("n", [0, 1, 2, 3, 7, 10, 31, 100, 501])
@pytest.mark.parametrize("size", [1, 2, 3, 32, 100, 500])
def test_equivalent_to_old_slicing(n, size):
    items = list(range(n))
    assert list(chunked_batches(items, size)) == _old_batches(items, size)


def test_empty_yields_no_batches():
    assert list(chunked_batches([], 5)) == []


def test_last_batch_may_be_short_and_order_preserved():
    assert list(chunked_batches(list("abcdefg"), 3)) == [
        ["a", "b", "c"],
        ["d", "e", "f"],
        ["g"],
    ]


def test_accepts_tuple_and_generator():
    assert list(chunked_batches((1, 2, 3, 4), 2)) == [[1, 2], [3, 4]]
    assert list(chunked_batches(iter(range(5)), 2)) == [[0, 1], [2, 3], [4]]


@pytest.mark.parametrize("bad_size", [-5, -1, 0, True, False, 2.5, "3", None])
def test_illegal_size_fails_closed_eagerly(bad_size):
    # 配置错误必须在调用点就响，不等迭代、不静默零批丢记录。
    with pytest.raises(ChunkingError):
        chunked_batches([1, 2, 3], bad_size)


@pytest.mark.parametrize("bad_items", [None, "abcdef", b"abcdef", bytearray(b"ab"), 42])
def test_illegal_items_fail_closed(bad_items):
    with pytest.raises(ChunkingError):
        chunked_batches(bad_items, 2)


def test_single_exit_delegates_to_more_itertools_no_hand_fallback():
    source = (ROOT / "src/common/chunking.py").read_text(encoding="utf-8")
    assert "more_itertools" in source and "chunked" in source
    assert "range(0, len" not in source


@pytest.mark.parametrize(
    "rel",
    [
        "src/kernels/audit/__init__.py",
        "src/knowledge/local_embedding.py",
        "src/pipelines/sinks.py",
        "src/pipelines/aggregation.py",
    ],
)
def test_old_hand_chunking_deleted_from_sites(rel):
    source = (ROOT / rel).read_text(encoding="utf-8")
    assert "chunked_batches" in source
    # aggregation 的 sliding 窗口是重叠步进、语义不同，保留其 range；
    # 其余三面手写分批 range 必须清零。
    if "aggregation" not in rel:
        assert "range(0, len" not in source


def test_database_sink_negative_batch_size_no_silent_drop():
    from src.pipelines.sinks import DatabaseSink

    # Negative batch size is refused at construction with the
    # pipeline error type (earlier/stricter than write-time
    # ChunkingError); it can never silently drop records.
    from src.pipelines.base import PipelineError
    with pytest.raises(PipelineError):
        DatabaseSink("t", connection_string=":memory:", batch_size=-5)


def test_database_sink_batches_still_write_all():
    from src.pipelines.sinks import DatabaseSink

    import sqlite3

    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (a INTEGER)")
    sink = DatabaseSink("t", connection_factory=lambda: conn, batch_size=2)
    sink.open()
    try:
        written = sink.write_batch([{"a": i} for i in range(5)])
    finally:
        sink.close()
    assert written == 5


def test_tumbling_window_equivalence_and_negative_fails_closed():
    from src.pipelines.aggregation import WindowedAggregator
    from src.pipelines.base import PipelineContext

    records = [{"v": float(i)} for i in range(10)]
    agg = WindowedAggregator("v", window_type="tumbling", window_size=3, agg_func="sum")
    out = agg.aggregate(records, PipelineContext())
    assert [(r["window_start"], r["window_end"], r["sum"], r["count"]) for r in out] == [
        (0, 2, 3.0, 3),
        (3, 5, 12.0, 3),
        (6, 8, 21.0, 3),
        (9, 9, 9.0, 1),
    ]

    # Invalid window config fails fast at construction
    # (aggregation-check), never fabricates windows.
    from src.pipelines.base import PipelineError

    with pytest.raises(PipelineError):
        WindowedAggregator("v", window_type="tumbling", window_size=-3, agg_func="sum")
