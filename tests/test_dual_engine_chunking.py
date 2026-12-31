"""Dual-engine 240A: batch chunking judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.chunking import ChunkingError, chunked_batches
from src.dual_engine.chunking_judgement import build_request


def test_contract_shape():
    request = build_request("chunking", "global_legacy",
                            {"phase": "size"})
    assert request["method"] == "chunking"
    assert request["space_id"] == "global_legacy"


def test_batches_short_tail_and_empty():
    assert list(chunked_batches([1, 2, 3, 4, 5], 2)) == [
        [1, 2], [3, 4], [5]]
    assert list(chunked_batches([], 2)) == []
    assert list(chunked_batches([1, None, 3], 2)) == [[1, None], [3]]
    assert list(chunked_batches({"a": 1, "b": 2}, 1)) == [["a"], ["b"]]


def test_generator_streams_lazily():
    pulled = []

    def gen():
        for value in [1, 2, 3]:
            pulled.append(value)
            yield value

    batches = chunked_batches(gen(), 2)
    assert pulled == []
    assert next(batches) == [1, 2]
    assert list(batches) == [[3]]


def test_invalid_gates_fail_closed_at_call_site():
    for size in (0, -1, True, 1.5, "2", None):
        with pytest.raises(ChunkingError, match="批大小须正整数"):
            chunked_batches([1, 2, 3], size)
    for items in (None, 42, "abc", b"abc", bytearray(b"abc")):
        with pytest.raises(ChunkingError):
            chunked_batches(items, 2)
