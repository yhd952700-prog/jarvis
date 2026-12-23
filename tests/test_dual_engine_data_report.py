"""Dual-engine 217A: data report judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.data_ops.report_render import ReportError, render_report
from src.dual_engine.data_report_judgement import (
    build_request,
    envelope_space_id,
)


def test_contract_shape():
    request = build_request("render_report", "sp1", {"phase": "space"})
    assert request["method"] == "render_report"
    assert request["space_id"] == "sp1"
    assert envelope_space_id("") == "global_legacy"
    assert envelope_space_id(" sp1 ") == "sp1"


def test_markdown_summary_and_title_fallback():
    out = render_report(
        space_id="sp1", title="  ", fmt="markdown",
        columns=["name", "amt"],
        rows=[{"name": "a|b", "amt": 10}, {"name": "c", "amt": 20.0}])
    assert out["title"] == "报表"
    assert out["row_count"] == 2
    assert out["summary"]["amt"] == {
        "count": 2, "sum": 30.0, "avg": 15.0, "min": 10.0, "max": 20.0}
    assert "name" not in out["summary"]
    assert "a\\|b" in out["content"]


def test_csv_injection_escape_decided_by_core():
    out = render_report(
        space_id="sp1", title="t", fmt="csv", columns=["v"],
        rows=[{"v": "=1+1"}, {"v": "ok"}, {"v": -3}, {"v": True},
              {"v": None}])
    lines = out["content"].splitlines()
    assert lines[1] == "'=1+1"
    assert lines[2] == "ok"
    assert lines[3] == "'-3"
    assert lines[4] == "true"
    assert lines[5] == '""'  # csv writer quotes a lone empty cell


def test_html_escape_and_mixed_column_no_summary():
    out = render_report(
        space_id="sp1", title="<x>", fmt="html", columns=["v"],
        rows=[{"v": 1}, {"v": "s"}])
    assert out["summary"] == {}
    assert "&lt;x&gt;" in out["content"]


def test_gates_fail_closed():
    with pytest.raises(ReportError):
        render_report(space_id=" ", title="t", rows=[], columns=["a"])
    with pytest.raises(ReportError):
        render_report(space_id="sp1", title="t", rows=[],
                      columns=["a"], fmt="pdf")
    with pytest.raises(ReportError):
        render_report(space_id="sp1", title="t", rows=[], columns=[])
    with pytest.raises(ReportError):
        render_report(space_id="sp1", title="t", rows="x",
                      columns=["a"])
    with pytest.raises(ReportError):
        render_report(space_id="sp1", title="t", rows=[["a"]],
                      columns=["a"])
    with pytest.raises(ReportError):
        render_report(space_id="sp1", title="t", rows=[{"b": 1}],
                      columns=["a"])
