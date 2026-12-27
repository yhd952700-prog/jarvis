"""Evidence shape guards (evidence-check 20261226)."""
from __future__ import annotations

import json

import pytest

from src.ai import evidence_chain as ev


def test_garbage_stamp_and_repr_fields_never_valid():
    src = ev.normalize_source({
        "url": "https://example.com", "excerpt": ["x 42"],
        "fetched_at": "not-a-date", "title": ["t"], "kind": "file",
        "file_path": ["/etc/passwd"]})
    assert src["valid"] is False
    assert src["excerpt"] == "" and src["title"] != "['t']"
    assert src["file_path"] == "" and src["fetched_at"] == ""
    future = ev.normalize_source({
        "url": "https://example.com", "excerpt": "x",
        "fetched_at": "2999-01-01T00:00:00Z"})
    assert future["valid"] is False
    assert ev.normalize_source("junk")["valid"] is False


def test_record_shapes_judged(tmp_path):
    with pytest.raises(ev.EvidenceChainError):
        ev.record_run(space_id=["alice"], question="q", claims=[],
                      path=tmp_path / "e.json")
    with pytest.raises(ev.EvidenceChainError):
        ev.record_run(space_id="s", question="q", claims="abc",
                      path=tmp_path / "e.json")
    run = ev.record_run(
        space_id="s", question="q",
        claims=[{"text": "t", "claim_id": "same", "value": float("nan"),
                 "sources": [{"url": "https://e.com", "excerpt": "x",
                              "source_id": "same"}] * 3},
                {"text": "t2", "claim_id": "same", "value": ["293"]},
                "junk"],
        provider_errors="oops", task_id=["x"],
        path=tmp_path / "e.json")
    assert len(run["claims"]) == 2
    assert run["claims"][0]["value"] is None
    assert run["claims"][1]["value"] is None
    assert run["claims"][0]["claim_id"] != run["claims"][1]["claim_id"]
    ids = [s["source_id"] for s in run["claims"][0]["sources"]]
    assert len(set(ids)) == 3
    assert run["provider_errors"] == [] and run["task_id"] == ""


def test_legacy_bad_rows_do_not_crash(tmp_path):
    path = tmp_path / "e.json"
    path.write_text(json.dumps({"runs": [
        "junk", {"run_id": "r1", "space_id": "s", "status": "bogus",
                 "claims": "junk", "counts": {"a": "x"}},
        {"run_id": "r1", "space_id": "s", "question": "dup"}]}))
    rows = ev.list_runs(space_id="s", path=path)
    assert len(rows) == 1 and rows[0]["status"] == "unverified"
    assert rows[0]["claims"] == [] and rows[0]["counts"] == {
        "supported": 0, "conflict": 0, "not_found": 0,
        "unverified": 0}
    assert ev.latest_evidence(space_id="s", path=path)["run_id"] == "r1"
    assert ev.status(space_id="s", path=path)["runs"] == 1
    assert ev.get_run(["r1"], space_id="s", path=path) is None


def test_scholarly_payload_shapes():
    assert ev.search_openalex(
        "q", getter=lambda u, t: ["x"])["sources"] == []
    assert ev.search_openalex(
        "q", getter=lambda u, t: {"results": ["x", {
            "id": "https://e.com", "display_name": ["t"],
            "abstract_inverted_index": {"word": ["bad", 0]}}]}
    )["sources"][0]["excerpt"] == "word"
    assert ev.search_crossref(
        "q", getter=lambda u, t: "x")["sources"] == []
    out = ev.search_crossref("q", getter=lambda u, t: {"message": {
        "items": [{"DOI": "10.1/x", "title": "abc",
                   "published": {"date-parts": [["bad", 2026]]}}]}})
    assert out["sources"][0]["title"] == "abc"
    assert out["sources"][0]["published_at"] == "2026"


def test_research_params_judged(tmp_path, monkeypatch):
    from src.ai import web_research
    monkeypatch.setattr(web_research, "enabled", lambda: False)
    run = ev.research(space_id="s", question="q", max_results="x",
                      deep_read_top="x", include_scholarly="false",
                      path=tmp_path / "e.json")
    assert run["status"] == "not_found"
    assert run["provider_errors"]
