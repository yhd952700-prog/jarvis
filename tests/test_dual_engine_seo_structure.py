"""SEO structure judgement: TS sole authority (dual141 A)."""
from __future__ import annotations

import pytest

from src.ai import seo_check as seo
from src.dual_engine import seo_structure as contract

BODY = (
    "# Wholesale Skincare Guide\n\n"
    "Wholesale skincare sourcing helps buyers compare quality and price. "
    "A clear guide explains minimum orders, lead times and packaging. "
    "Buyers also check certificates before they place a first order.\n\n"
    "## Choosing a Supplier\n\n"
    "Compare samples from several suppliers. Ask about private label "
    "options and shipping terms. Wholesale skincare margins depend on "
    "repeat orders and steady quality control.\n"
)


def test_contract_methods_and_envelope():
    assert frozenset({"analyze", "validate_space"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_analyze_report_and_space_isolation(tmp_path):
    p = tmp_path / "seo.json"
    r = seo.analyze(space_id="s1", title="Wholesale Skincare Guide",
                    body=BODY, keywords=["wholesale skincare"],
                    meta_description="A practical wholesale skincare guide.",
                    path=p)
    assert r["engine"] == "seo-structure-v1"
    assert r["headings"] == {"h1": 1, "h2": 1, "h3": 0}
    assert r["keywords"][0]["in_title"] is True
    assert "keyword_stuffing" in {i["code"] for i in r["issues"]}
    assert len(seo.list_reports(space_id="s1", path=p)) == 1
    assert seo.list_reports(space_id="s2", path=p) == []


def test_rejections_fail_closed(tmp_path):
    p = tmp_path / "seo.json"
    with pytest.raises(seo.SeoError):
        seo.analyze(space_id="", title="t", body=BODY, path=p)
    with pytest.raises(seo.SeoError):
        seo.analyze(space_id="s1", title="t", body="  ", path=p)
    with pytest.raises(seo.SeoError):
        seo.list_reports(space_id="", path=p)


def test_flags_and_score(tmp_path):
    p = tmp_path / "seo.json"
    r = seo.analyze(space_id="s1", title="x", body="short text only",
                    keywords=["absent phrase"], path=p)
    codes = [i["code"] for i in r["issues"]]
    assert codes[:3] == ["title_too_short", "meta_missing", "no_h1"]
    assert "keyword_missing" in codes
    assert r["score"] == max(0, 100 - 12 * len(codes))
