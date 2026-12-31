"""codebase-memory-mcp audit guard: code-graph index freshness judgement.

Design learned from DeusData/codebase-memory-mcp (MIT, Copyright (c) 2025
DeusData): index freshness + coverage checks before answering from the
graph. A stale or partial index must never answer as current.
"""
from src.common.graph_value import (
    code_index_may_answer,
    judged_code_index_state,
)

HEAD = "a" * 40


def test_fresh_complete_index_may_answer():
    assert judged_code_index_state(HEAD, HEAD, "complete") == "fresh"
    assert code_index_may_answer(HEAD, HEAD, "complete") is True


def test_stale_commit_refused():
    assert judged_code_index_state("b" * 40, HEAD, "complete") == "stale"
    assert code_index_may_answer("b" * 40, HEAD, "complete") is False


def test_partial_coverage_not_fresh():
    assert judged_code_index_state(HEAD, HEAD, "partial") == "partial"
    assert code_index_may_answer(HEAD, HEAD, "partial") is False


def test_garbage_never_fresh():
    for bad in (None, True, 1, "", "A" * 40, "a" * 39, "g" * 40, HEAD + " "):
        assert judged_code_index_state(bad, HEAD, "complete") is None
        assert code_index_may_answer(bad, HEAD, "complete") is False
    assert judged_code_index_state(HEAD, HEAD, "Complete") is None
    assert judged_code_index_state(HEAD, HEAD, None) is None
