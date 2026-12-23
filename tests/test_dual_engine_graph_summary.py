"""Dual-engine 228A: graph/summary/memory judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.graph_summary_judgement import build_request
from src.intelligence._common import IntelError
from src.intelligence.graph_summary_memory import (
    extractive_summary,
    graph_path_check,
    memory_consolidation_plan,
)


def test_contract_shape():
    request = build_request(
        "graph_summary", "space-a", {"phase": "graph"})
    assert request["method"] == "graph_summary"
    assert request["space_id"] == "space-a"


def test_graph_active_expired_foreign():
    out = graph_path_check("space-a", at_time="2026-06-01T00:00:00Z",
        triples=[
            {"subject": "a", "predicate": "p", "object": "b",
             "valid_from": "2026-01-01T00:00:00Z",
             "valid_to": "2027-01-01T00:00:00Z"},
            {"subject": "c", "predicate": "p", "object": "d",
             "valid_from": "2025-01-01T00:00:00Z",
             "valid_to": "2025-06-01T00:00:00Z"},
            {"space_id": "space-b", "subject": "x", "predicate": "p",
             "object": "y", "valid_from": "2026-01-01T00:00:00Z"},
        ])
    assert [r["subject"] for r in out["active"]] == ["a"]
    assert [r["subject"] for r in out["expired"]] == ["c"]
    assert out["dropped_cross_space"] == 1
    assert out["second_authority"] is False


def test_summary_ranking_and_numbers():
    out = extractive_summary("s", max_sentences=2, sentences=[
        {"text": "cats sleep well", "source_ref": "r1"},
        {"text": "cats cats dogs 42%", "source_ref": "r2"},
        {"text": "unrelated topic here", "source_ref": "r3"},
        {"space_id": "other", "text": "cats", "source_ref": "r4"},
    ])
    assert out["dropped_cross_space"] == 1
    assert out["mode"] == "extractive_deterministic"
    assert out["model_used"] is False
    assert set(out["source_refs"]) <= {"r1", "r2", "r3"}
    assert len(out["source_refs"]) == 2


def test_summary_evil_lt_negative_cap_slice():
    class LyingLt(int):
        def __lt__(self, other):
            return False

    out = extractive_summary("s", max_sentences=LyingLt(-1), sentences=[
        {"text": "alpha beta", "source_ref": "r1"},
        {"text": "alpha gamma", "source_ref": "r2"},
        {"text": "delta epsilon", "source_ref": "r3"},
    ])
    assert len(out["source_refs"]) == 2


def test_plan_duplicates_expired():
    out = memory_consolidation_plan(
        "s", now="2026-06-01T00:00:00Z", entries=[
            {"id": "e1", "text": "Same  Text"},
            {"id": "e2", "text": "same text",
             "expires_at": "2026-01-01T00:00:00Z"},
            {"id": "e3", "text": "other",
             "expires_at": "2027-01-01T00:00:00Z"},
            {"space_id": "x", "id": "e4", "text": "same text"},
        ])
    assert out["duplicate_groups"] == [["e1", "e2"]]
    assert out["expired_ids"] == ["e2"]
    assert out["deletes_performed"] is False
    assert out["approval_required"] is True
    assert out["dropped_cross_space"] == 1


def test_gates_fail_closed():
    with pytest.raises(IntelError):
        graph_path_check("  ", triples=[], at_time="2026-01-01T00:00:00Z")
    with pytest.raises(IntelError):
        graph_path_check("s", triples=[], at_time="nope")
    with pytest.raises(IntelError):
        extractive_summary("s", sentences=[], max_sentences=0)
    with pytest.raises(IntelError):
        extractive_summary("s", sentences=[], max_sentences=True)
    with pytest.raises(IntelError):
        extractive_summary("s", sentences=[])
    with pytest.raises(IntelError):
        memory_consolidation_plan("s", entries=[{"id": "e"}])


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.graph_summary_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        graph_path_check("s", triples=[],
                         at_time="2026-01-01T00:00:00Z")
