"""more-itertools sliding-window authority equivalence (global27 shard B).

Hand-written range+slice sliding windows in evaluation n-grams,
skill-draft evidence shingles and pipeline sliding aggregation are
replaced by ``src.common.windowing.sliding_windows`` delegating to
``more_itertools.windowed``.  Only complete windows are produced
(the three legacy contracts); invalid size/step fail closed instead
of fabricating empty/weird windows.
"""

from __future__ import annotations

import hashlib
import inspect
from collections import Counter

import pytest

from src.common.windowing import WindowingError, sliding_windows


def _legacy_windows(values, size, step=1):
    return [
        tuple(values[i : i + size])
        for i in range(0, len(values) - size + 1, step)
    ]


@pytest.mark.parametrize("n", [0, 1, 2, 3, 5, 10])
@pytest.mark.parametrize("size", [1, 2, 3, 5])
@pytest.mark.parametrize("step", [1, 2, 3])
def test_equivalent_to_legacy_full_windows(n, size, step):
    values = list(range(n))
    assert list(sliding_windows(values, size, step=step)) == _legacy_windows(
        values, size, step
    )


def test_string_windows_are_char_tuples():
    assert list(sliding_windows("abcd", 3)) == [("a", "b", "c"), ("b", "c", "d")]


def test_generator_input_streams():
    assert list(sliding_windows(iter([1, 2, 3]), 2)) == [(1, 2), (2, 3)]


def test_incomplete_tail_never_padded():
    # more_itertools.windowed pads short input with fillvalue; the
    # single exit must suppress incomplete windows (legacy contract).
    assert list(sliding_windows([1, 2], 3)) == []
    assert list(sliding_windows([], 2)) == []
    assert list(sliding_windows([1, None, 3], 2)) == [(1, None), (None, 3)]


@pytest.mark.parametrize("size", [0, -1, -3, True, 1.5, "2", None])
def test_invalid_size_fail_closed_at_call_site(size):
    with pytest.raises(WindowingError):
        sliding_windows([1, 2, 3], size)


@pytest.mark.parametrize("step", [0, -1, True, 1.5, "1", None])
def test_invalid_step_fail_closed_at_call_site(step):
    with pytest.raises(WindowingError):
        sliding_windows([1, 2, 3], 2, step=step)


@pytest.mark.parametrize("items", [None, 42, b"abc", bytearray(b"abc"), {"a": 1}])
def test_invalid_items_fail_closed(items):
    with pytest.raises(WindowingError):
        sliding_windows(items, 2)


def test_ngrams_contract_and_invalid_n():
    # 手写 _ngrams 已删，BLEU 归 sacrebleu 唯一权威；非法阶数仍 fail-closed。
    from src.evaluation import metrics
    from src.evaluation.metrics import bleu_score

    assert not hasattr(metrics, "_ngrams")
    assert bleu_score("a b a", "a b a", max_n=2) == pytest.approx(1.0)
    assert bleu_score("a", "b", max_n=2) == 0.0
    for bad in (0, -1, True, 1.5):
        with pytest.raises((ValueError, WindowingError)):
            bleu_score("a b", "a b", max_n=bad)


def test_evidence_shingles_contract():
    from src.gateway.skill_draft_auto import evidence_shingles

    text = "hello world evidence text"
    normalized = "helloworldevidencetext"  # _normalize_evidence strips non-word chars
    expected = []
    seen = set()
    for i in range(len(normalized) - 2):
        hashed = hashlib.sha256(normalized[i : i + 3].encode()).hexdigest()[:16]
        if hashed not in seen:
            seen.add(hashed)
            expected.append(hashed)
    assert evidence_shingles([text]) == expected
    assert evidence_shingles("not-a-list") == []


def test_sliding_aggregation_contract_and_invalid():
    from src.pipelines.aggregation import WindowedAggregator

    records = [{"v": float(i)} for i in range(5)]
    agg = WindowedAggregator(
        "v", window_type="sliding", window_size=3, slide=2, agg_func="avg"
    )
    assert agg.aggregate(records, None) == [
        {"window_start": 0, "window_end": 2, "avg": 1.0, "count": 3},
        {"window_start": 2, "window_end": 4, "avg": 3.0, "count": 3},
    ]
    # Legacy defects: window_size=0/-2 fabricated empty/oversized
    # windows, slide=0 silently became 1, slide=-1 silently empty.
    for kwargs in (
        {"window_size": 0},
        {"window_size": -2},
        {"window_size": True},
        {"window_size": 3, "slide": 0},
        {"window_size": 3, "slide": -1},
        {"window_size": 3, "slide": True},
    ):
        # Invalid window config fails fast at construction
        # (aggregation-check), never fabricates windows.
        from src.pipelines.base import PipelineError

        with pytest.raises(PipelineError):
            WindowedAggregator("v", window_type="sliding", agg_func="avg", **kwargs)


def test_call_sites_delegate_to_single_exit():
    from src.evaluation import metrics
    from src.gateway import skill_draft_auto
    from src.pipelines import aggregation

    for module in (skill_draft_auto, aggregation):
        assert "sliding_windows" in inspect.getsource(module)
    # metrics 的 n-gram 判定归 sacrebleu，不再手写滑窗。
    assert "sacrebleu" in inspect.getsource(metrics)
    assert not hasattr(metrics, "_ngrams")
    assert "range(len(normalized) - _SHINGLE_N + 1)" not in inspect.getsource(
        skill_draft_auto.evidence_shingles
    )
