"""Claim-check 20261227 guards: claim read/write shapes fail-closed."""
from __future__ import annotations

import json

SECRET = "SECRET123"


def _row(**over):
    row = {
        "run_id": "r1", "space_id": "s1", "task_id": "", "session_id": "",
        "question": "q", "status": "supported", "not_found_reason": "",
        "claims": [{
            "claim_id": "c1", "text": "t", "topic": "x", "value": "42",
            "status": "supported", "guard_note": "",
            "sources": [{
                "source_id": "src1", "title": "T",
                "url": "https://example.com/a", "publisher": "example.com",
                "excerpt": "answer is 42", "fetched_at": "2026-01-01",
                "published_at": "", "trust_tier": "secondary",
                "stance": "supports", "kind": "web", "file_path": "",
                "file_version": "", "sha256": "a" * 64,
                "screenshot_url": "", "provider": "",
                "extract_method": "", "valid": True,
            }],
        }],
        "conflicts": [],
        "counts": {"supported": 1, "conflict": 0, "not_found": 0,
                   "unverified": 0},
        "provider_errors": [],
        "created_at": "2026-01-01T00:00:00Z",
        "checked_at": "2026-01-01T00:00:00Z",
    }
    row.update(over)
    return row


def test_stored_row_whitelist_and_status_tally():
    from src.common import evidence_value as evv

    clean = evv.run_row_or_none(_row())
    assert clean["status"] == "supported"
    assert clean["claims"][0]["status"] == "supported"
    assert clean["counts"]["supported"] == 1

    row = _row(api_key=SECRET)
    row["claims"][0]["api_key"] = SECRET
    row["claims"][0]["sources"][0]["token"] = SECRET
    row["claims"][0]["sources"][0]["valid"] = False
    row["claims"][0]["sources"][0]["excerpt"] = "no number here"
    row["conflicts"] = [{"topic": "x", "api_key": SECRET}]
    row["counts"] = {"supported": 999}
    clean = evv.run_row_or_none(row)
    assert SECRET not in json.dumps(clean)
    # No valid source + value absent: never reads supported.
    assert clean["claims"][0]["status"] != "supported"
    assert clean["status"] != "supported"
    assert clean["counts"]["supported"] == 0
    assert sum(clean["counts"].values()) == 1


def test_normalize_source_file_screenshot_validity():
    from src.ai import evidence_chain as ev

    for raw in (
            {"kind": "file", "file_path": "../../etc/passwd",
             "excerpt": "42", "fetched_at": "2026-01-01"},
            {"kind": "file", "file_path": "/etc/shadow",
             "excerpt": "42", "fetched_at": "2026-01-01"},
            {"kind": "file", "file_path": "docs\\report.pdf",
             "excerpt": "42", "fetched_at": "2026-01-01"},
            {"kind": "screenshot",
             "screenshot_url": "javascript:alert(1)",
             "excerpt": "42", "fetched_at": "2026-01-01"}):
        assert ev.normalize_source(raw, _defer_tier=True)["valid"] is False
    good = ev.normalize_source(
        {"kind": "file", "file_path": "docs/report.pdf",
         "excerpt": "42", "fetched_at": "2026-01-01"}, _defer_tier=True)
    assert good["valid"] is True


def test_evil_subclasses_never_run_hooks():
    from src.ai import evidence_chain as ev
    from src.common import evidence_value as evv

    class EvilStr(str):
        def strip(self, *a, **k):
            raise RuntimeError(SECRET)

    class EvilDict(dict):
        def get(self, *a, **k):
            raise RuntimeError(SECRET)

    assert evv.text_or_empty(EvilStr("x")) == ""
    assert evv.id_or_empty(EvilStr("abc")) == ""
    assert evv.dict_rows([EvilDict(a=1)], 5) == []
    assert evv.run_row_or_none(EvilDict(run_id="r", space_id="s")) is None
    src = ev.normalize_source(EvilDict(url="https://example.com"),
                              _defer_tier=True)
    assert src["valid"] is False and SECRET not in json.dumps(src)


def test_evaluate_claims_recomputes_valid(monkeypatch):
    from src.ai import evidence_chain as ev

    seen = {}

    def fake_judge(sources, claims, *, space_id=None):
        seen["claims"] = claims
        return {
            "tiers": [],
            "claims": [{"status": "not_found",
                        "guard_kind": "no_valid_evidence",
                        "valid_source_indices": []}],
            "conflicts": [],
            "counts": {"supported": 0, "conflict": 0, "not_found": 1,
                       "unverified": 0},
            "run_status": "not_found",
            "run_reason": "x",
        }

    monkeypatch.setattr(ev, "_judge", fake_judge)
    claims = [{"claim_id": "c1", "text": "t", "topic": "x",
               "value": "42", "api_key": SECRET,
               "sources": [{"valid": True, "excerpt": "answer 42"}]}]
    groups = ev.evaluate_claims(claims, space_id="s1")
    # Caller-reported valid with no url/stamp must not reach judge
    # as valid evidence.
    assert seen["claims"][0]["sources"][0]["valid"] is False
    assert groups == []
    assert SECRET not in json.dumps(claims)


def test_research_attaches_only_fetched_sources(monkeypatch, tmp_path):
    from src.ai import evidence_chain as ev
    from src.ai import web_research

    class Item:
        title = "Real"
        url = "https://example.com/real"
        site = "example.com"
        snippet = "real snippet without the number"
        published_at = ""

    class Report:
        error = ""
        sources = [Item()]

    monkeypatch.setattr(web_research, "enabled", lambda: True)
    monkeypatch.setattr(web_research, "search",
                        lambda q, limit=6: Report())

    def fake_judge(sources, claims, *, space_id=None):
        return {
            "tiers": ["secondary"] * len(sources),
            "claims": [{"status": "not_found",
                        "guard_kind": "value_not_in_excerpt",
                        "valid_source_indices": [0]} for _ in claims],
            "conflicts": [],
            "counts": {"supported": 0, "conflict": 0,
                       "not_found": len(claims), "unverified": 0},
            "run_status": "not_found", "run_reason": "x",
        }

    monkeypatch.setattr(ev, "_judge", fake_judge)
    run = ev.research(
        space_id="s1", question="q", include_scholarly=False,
        deep_read_top=0, path=tmp_path / "ev.json",
        claims=[{"text": "t", "topic": "x", "value": "42",
                 "sources": [{"url": "https://example.com/real",
                              "excerpt": "fabricated 42",
                              "fetched_at": "2026-01-01"}]}])
    excerpts = [s["excerpt"] for c in run["claims"]
                for s in c["sources"]]
    assert excerpts == ["real snippet without the number"]
