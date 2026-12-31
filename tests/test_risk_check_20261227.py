"""Risk-check 20261227: contract-review risk verdict refill judged.

Probe-proven: garbage gate action proceeded, non-dict verdicts
crashed, container category/risk (secret-shaped) rode into the
review output, negative offsets wrapped the evidence excerpt,
huge offsets/counts and bare-string not_found rode verbatim,
title_len garbage crashed or truncated backwards. Only the TS
core's true shape, consistent with the probed facts, refills.
"""
import pytest

from src.ai import contract_review as cr

TEXT = "governing law " + "lorem ipsum dolor sit amet " * 20
OFFSET = TEXT.find("governing law")
FINDING = {
    "category": "Governing Law", "risk": "review", "offset": OFFSET,
    "excerpt_start": max(0, OFFSET - 60),
    "excerpt_end": OFFSET + len("governing law") + 60,
}
MISSING = [name for name in cr.CHECKLIST if name != "Governing Law"]


def verdict(**over):
    base = {"action": "ok", "title_len": 1, "findings": [dict(FINDING)],
            "not_found_categories": list(MISSING), "high_risk_count": 0}
    base.update(over)
    return base


def run(monkeypatch, gate, review):
    monkeypatch.setattr(
        cr, "_judge",
        lambda phase, params: gate if phase == "gate" else review)
    return cr.review_contract(text=TEXT, title="T")


def test_true_shape_refills(monkeypatch):
    out = run(monkeypatch, {"action": "ok"}, verdict())
    assert out["high_risk_count"] == 0
    assert out["findings"][0]["risk"] == "review"
    assert out["findings"][0]["evidence"]["offset"] == OFFSET
    assert out["not_found_categories"] == MISSING


def test_gate_garbage_refused(monkeypatch):
    for gate in ({"action": {"api_key": "SECRET"}}, "false",
                 {"action": "ok", "api_key": "SECRET"},
                 {"action": "raise_short"}):
        with pytest.raises(cr.ContractError) as exc:
            run(monkeypatch, gate, verdict())
        assert "SECRET" not in str(exc.value)


def test_review_garbage_refused(monkeypatch):
    bad = [
        "garbage",
        verdict(findings="abc"),
        verdict(findings=[{**FINDING, "risk": {"api_key": "SECRET"}}]),
        verdict(findings=[{**FINDING, "risk": "high"}]),
        verdict(findings=[{**FINDING, "category": {"api_key": "SECRET"}}]),
        verdict(findings=[{**FINDING, "excerpt_start": -50,
                           "excerpt_end": -1, "offset": -1}]),
        verdict(findings=[{**FINDING, "excerpt_end": 10 ** 9,
                           "offset": 10 ** 9}]),
        verdict(high_risk_count=999),
        verdict(high_risk_count="false"),
        verdict(title_len=-1),
        verdict(title_len={"api_key": "SECRET"}),
        verdict(not_found_categories="Arbitration"),
        verdict(not_found_categories=[]),
        verdict(api_key="SECRET"),
    ]
    for review in bad:
        with pytest.raises(cr.ContractError) as exc:
            run(monkeypatch, {"action": "ok"}, review)
        assert "SECRET" not in str(exc.value)
