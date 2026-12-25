"""Dual-engine 306A: contract review judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.ai.contract_review import ContractError, review_contract


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import src.dual_engine.contract_review_judgement as contract

    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def test_short_text_gate():
    with pytest.raises(ContractError, match="过短"):
        review_contract(text="  short  ")
    with pytest.raises(ContractError, match="过短"):
        review_contract(text="")
    with pytest.raises(ContractError, match="过短"):
        review_contract(text=None)


def test_findings_first_needle_and_risk():
    text = (
        "This agreement is governed by governing law of X. "
        "Either party may terminate for convenience at any time. "
        "The parties agree to keep everything confidential here."
    )
    out = review_contract(text=text, title="MSA")
    cats = [f["category"] for f in out["findings"]]
    assert cats == [
        "Governing Law",
        "Termination For Convenience",
        "Confidentiality",
    ]
    risks = [f["risk"] for f in out["findings"]]
    assert risks == ["review", "high", "review"]
    assert out["high_risk_count"] == 1
    assert "Arbitration" in out["not_found_categories"]
    assert len(out["not_found_categories"]) == 9
    assert out["title"] == "MSA"
    assert out["engine"] == "rule-checklist-v1"
    for finding in out["findings"]:
        ev = finding["evidence"]
        assert ev["document_sha256"] == out["document_sha256"]
        assert isinstance(ev["offset"], int) and ev["offset"] >= 0
        assert ev["excerpt"]


def test_chinese_needles_and_title_truncation():
    text = "本合同适用法律为中华人民共和国法律，双方负有保密义务，" \
           "任何一方不得从事竞业限制行为，违约金另行约定。" * 2
    out = review_contract(text=text, title="标" * 200)
    cats = {f["category"] for f in out["findings"]}
    assert "Governing Law" in cats
    assert "Confidentiality" in cats
    assert "Non-Compete" in cats
    assert "Liquidated Damages" in cats
    assert len(out["title"]) == 120


def test_no_findings():
    text = "The quick brown fox jumps over the lazy dog again " \
           "and again in the meadow under a clear blue sky."
    out = review_contract(text=text)
    assert out["findings"] == []
    assert out["high_risk_count"] == 0
    assert len(out["not_found_categories"]) == 12
    assert out["title"] == ""


def test_excerpt_window_and_newline_fold():
    pad = "x" * 100
    text = pad + "\nconfidential\n" + "y" * 100
    out = review_contract(text=text)
    assert len(out["findings"]) == 1
    ev = out["findings"][0]["evidence"]
    assert ev["offset"] == 101
    assert "\n" not in ev["excerpt"]
    assert len(ev["excerpt"]) == 60 + len("confidential") + 60
