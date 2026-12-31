"""Dual-engine 220A: collab edit judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.collab_edit import compare_version_vectors, presence_status
from src.dual_engine.collab_edit_judgement import build_request


def test_contract_shape():
    request = build_request(
        "compare_version_vectors", "global_legacy", {"phase": "check"})
    assert request["method"] == "compare_version_vectors"
    assert request["space_id"] == "global_legacy"


def test_compare_relations():
    assert compare_version_vectors({"a": 1}, {"a": 1}) == "equal"
    assert compare_version_vectors({"a": 2}, {"a": 1, "b": 0}) == "ahead"
    assert compare_version_vectors({"a": 1}, {"a": 1, "b": 1}) == "behind"
    assert compare_version_vectors({"a": 2}, {"b": 1}) == "concurrent"


def test_compare_gates():
    with pytest.raises(ValueError, match="must be dict"):
        compare_version_vectors([("a", 1)], {})
    with pytest.raises(ValueError, match="actor->int>=0"):
        compare_version_vectors({"a": True}, {})
    with pytest.raises(ValueError, match="actor->int>=0"):
        compare_version_vectors({}, {"": 1})


def test_presence_verdicts():
    result = presence_status(
        [
            {"space_id": "s1", "actor": "ann", "last_seen_utc": 90},
            {"space_id": "s1", "actor": "bob", "last_seen_utc": 10},
            {"space_id": "s2", "actor": "cat", "last_seen_utc": 99},
            {"space_id": "s1", "actor": "dan", "last_seen_utc": "soon"},
        ],
        space_id="s1", now=100.0, ttl_seconds=60.0)
    assert result == {
        "online": [{"actor": "ann", "last_seen_utc": 90}],
        "expired": 2, "other_space": 1}


def test_presence_space_gate_and_nan():
    with pytest.raises(ValueError, match="space_id required"):
        presence_status([], space_id="", now=0.0, ttl_seconds=1.0)
    result = presence_status(
        [{"space_id": "s1", "actor": "ann",
          "last_seen_utc": float("nan")}],
        space_id="s1", now=100.0, ttl_seconds=60.0)
    assert result["expired"] == 1
    assert result["online"] == []
