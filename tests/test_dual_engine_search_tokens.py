"""Dual-engine 249A: search-token judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common import search_tokens as mod
from src.dual_engine.search_tokens_judgement import build_request


def test_contract_shape():
    request = build_request("token_runs", "global_legacy", {"phase": "runs"})
    assert request["method"] == "token_runs"
    assert request["space_id"] == "global_legacy"


def test_token_runs_and_segment():
    runs = mod.token_runs("Hello 世界 node.js café")
    assert [(r.text, r.bigram) for r in runs] == [
        ("Hello", False), ("世界", True), ("node.js", False),
        ("café", False)]
    assert mod.segment_tokens("世界人 hello HELLO") == [
        "世界", "界人", "hello", "hello"]
    assert mod.segment_text("a 世界") == "a 世界"
    assert mod.token_runs(None) == []
    assert mod.token_runs("") == []
    with pytest.raises(mod.SearchTokenError):
        mod.token_runs(123)  # type: ignore[arg-type]


def test_expand_and_query():
    assert mod.expand_run(mod.TokenRun("世界人", True)) == ["世界", "界人"]
    assert mod.expand_run(mod.TokenRun("Hello", False)) == ["hello"]
    assert mod.query_terms("Hello hello 世界 世界人", max_terms=3) == [
        "hello", "世界", "界人"]
    with pytest.raises(mod.SearchTokenError):
        mod.query_terms("x", max_terms=0)
    with pytest.raises(mod.SearchTokenError):
        mod.query_terms("x", max_terms=True)  # type: ignore[arg-type]
