"""query-check-b: query parameter / query-building judgement.

Defects (probe-verified): 15 list endpoints took offset with no
upper bound (offset=10**30 into SQLite OFFSET OverflowErrors);
cross-bot memory search built one LIKE clause per query term
(>1000 terms: expression tree too large); query_text/filter_value
str()-coerced non-strings into reprs; split_filter_list kept
unbounded item lengths and repr items; github digest repos list
was unbounded (one upstream call set per repo).
"""
import pathlib

import pytest


def test_query_value_offset_and_terms():
    from src.common.query_value import capped_query_terms, query_offset
    assert query_offset(0) == 0
    assert query_offset(5) == 5
    assert query_offset(10 ** 30) == 1_000_000
    assert query_offset(-3) == 0
    assert query_offset(True) == 0
    assert query_offset("junk") == 0
    terms = capped_query_terms([f"t{i}" for i in range(200)] + ["t0", 7, None])
    assert len(terms) == 32
    assert terms[0] == "t0"
    assert capped_query_terms("abc") == []
    assert capped_query_terms(["x" * 500, "ok"]) == ["ok"]


def test_query_text_shape_no_repr():
    from src.common.query_text import (
        contains_folded, fold_query, fold_text, like_escape)
    assert fold_query(["a"]) == ""
    assert fold_query(None) == ""
    assert fold_text({"a": 1}) == ""
    assert not contains_folded(["x"], "x")
    with pytest.raises(TypeError):
        like_escape(["%"])
    with pytest.raises(TypeError):
        like_escape(None)


def test_filter_value_shape_and_item_cap():
    from src.common.filter_value import (
        exact_tag_like_pattern, normalize_filter_text, split_filter_list)
    assert normalize_filter_text(" pending ") == "pending"
    assert normalize_filter_text("") is None
    with pytest.raises(ValueError):
        normalize_filter_text(["pending"])
    with pytest.raises(ValueError):
        normalize_filter_text("x" * 5000)
    assert split_filter_list("a,b,a") == ["a", "b"]
    assert split_filter_list(["a", 7, None, ["b"], "x" * 500]) == ["a"]
    assert split_filter_list({"a": 1}) == []
    assert split_filter_list(b"ab") == []
    with pytest.raises(TypeError):
        exact_tag_like_pattern(["t"])


def test_unbounded_offset_handlers_clamp():
    root = pathlib.Path(__file__).resolve().parents[1]
    files = [
        "src/api/routes/knowledge.py", "src/gateway/approvals.py",
        "src/gateway/approvals_center.py", "src/gateway/chat.py",
        "src/gateway/inbox.py", "src/gateway/knowledge_enterprise.py",
        "src/gateway/plans.py", "src/gateway/tasks_api.py",
        "src/gateway/usage_summary.py", "src/gateway/workflow.py",
    ]
    for rel in files:
        text = (root / rel).read_text(encoding="utf-8")
        assert "query_offset(offset)" in text, rel
        assert "offset: int = Query(default=0, ge=0)" not in text or \
            "query_offset" in text


def test_cross_bot_terms_and_repos_capped():
    root = pathlib.Path(__file__).resolve().parents[1]
    memory = (root / "src/gateway/account_memory.py").read_text(
        encoding="utf-8")
    assert "capped_query_terms(sorted(_memory_terms(needle)))" in memory
    connections = (root / "src/gateway/connections.py").read_text(
        encoding="utf-8")
    assert "split_filter_list(repos" in connections
