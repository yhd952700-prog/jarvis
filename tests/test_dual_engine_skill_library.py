"""Dual-engine 226A: skill library judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.dual_engine.skill_library_judgement import build_request
from src.gateway.skill_library import (
    catalog_with_install_state,
    compare_versions,
    display_category,
    filter_records,
    list_categories,
)


def test_contract_shape():
    request = build_request(
        "skill_library", "global_legacy", {"phase": "filter"})
    assert request["method"] == "skill_library"
    assert request["space_id"] == "global_legacy"


RECORDS = [
    {"name": "Alpha", "description": "pdf tools", "author": "Ann",
     "category": "Docs", "capabilities": ["read"],
     "source_tier": "own", "source": "user"},
    {"name": "beta", "description": "web search", "author": "Bo",
     "category": "", "capabilities": ["search", "read"],
     "source": "learned"},
    {"name": "Gamma", "description": "misc", "author": "",
     "capabilities": [], "source": "imported"},
]


def test_display_category():
    assert display_category(RECORDS[0]) == "Docs"
    assert display_category(RECORDS[1]) == "search"
    assert display_category(RECORDS[2]) == "general"
    assert display_category({"category": "  ", "capabilities": "xy"}) == "x"


def test_filter_records():
    assert [r["name"] for r in filter_records(RECORDS)] == [
        "Alpha", "beta", "Gamma"]
    assert [r["name"] for r in filter_records(RECORDS, q="PDF")] == ["Alpha"]
    assert [r["name"] for r in filter_records(
        RECORDS, category="search")] == ["beta"]
    assert [r["name"] for r in filter_records(
        RECORDS, source_tier="own")] == ["Alpha", "beta"]
    assert [r["name"] for r in filter_records(
        RECORDS, q="read", source_tier="third_party")] == []


def test_list_categories():
    assert list_categories(RECORDS) == [
        {"category": "Docs", "count": 1},
        {"category": "general", "count": 1},
        {"category": "search", "count": 1},
    ]
    assert list_categories([]) == []


def test_compare_versions():
    assert compare_versions("1.2.0", "1.10.0") == -1
    assert compare_versions("1.2", "1.2.0") == 0
    assert compare_versions("2", "1.9.9") == 1
    assert compare_versions("", "1.0") is None
    assert compare_versions("v1.0", "1.0") is None
    assert compare_versions("1.0-beta", "1.0") is None


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.skill_library_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        display_category(RECORDS[0])
    with pytest.raises(RuntimeError):
        filter_records(RECORDS)
    with pytest.raises(RuntimeError):
        list_categories(RECORDS)
    with pytest.raises(RuntimeError):
        compare_versions("1.0", "2.0")
    with pytest.raises(RuntimeError):
        catalog_with_install_state([])
