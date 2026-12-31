"""Claim-check-b guards: shadow/invisible/consistency residue."""
from src.common import evidence_value as ev

FAKE = "sk-" + "A" * 24
SRC = {"excerpt": "price is 42", "fetched_at": "2026-01-01",
       "url": "https://example.com"}


def _run(claims, **kw):
    row = {"run_id": "r1", "space_id": "s1", "status": "supported",
           "claims": claims}
    row.update(kw)
    return ev.run_row_or_none(row)


def test_shadow_vocab_reads_true_value():
    src = dict(SRC, kind="ｆｉｌｅ", file_path="docs/a.md",
               trust_tier="ｐｒｉｍａｒｙ", stance="ｓｕｐｐｏｒｔｓ")
    judged = ev.source_row_or_none(src)
    assert judged["kind"] == "file"
    assert judged["trust_tier"] == "primary"
    assert judged["stance"] == "supports"
    run = _run([{"claim_id": "c1", "text": "t", "topic": "price",
                 "value": "42", "status": "ｓｕｐｐｏｒｔｅｄ",
                 "sources": [SRC]}])
    assert run["claims"][0]["status"] == "supported"
    assert run["status"] == "supported"


def test_shadow_fields_and_evil_keys():
    run = ev.run_row_or_none({
        "run_id": "r1", "space_id": "s1", "status": "supported",
        "ｃｌａｉｍｓ": [{"claim_id": "c1", "text": "t", "value": "42",
                         "status": "supported", "sources": [SRC]}]})
    assert run["claims"][0]["claim_id"] == "c1"

    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError("hook")
        __hash__ = str.__hash__

    verdict = {EvilStr("tiers"): [], "claims": [], "conflicts": [],
               "counts": {s: 0 for s in ev.CLAIM_STATUSES},
               "run_status": "not_found",
               "run_reason": ev._RUN_REASONS["not_found"]}
    assert ev.evidence_verdict_or_none(verdict, [], [], [], []) is None
    assert ev.evidence_facts_or_none(
        [{EvilStr("host"): "h", "provider": "p"}], []) is None


def test_secret_and_invisible_text_refused():
    for bad in (FAKE, "sk- " + "A" * 24, "sk-|" + "A" * 24,
                "s.k.-" + "A" * 24, "abc\ufdd0def", "abc\u2800def",
                "!!!", "\u0301\u0301"):
        assert ev.text_or_empty("title " + bad, 300,
                                single_line=True) == "" or \
            ev.text_or_empty(bad, 300, single_line=True) == ""
    assert ev.text_or_empty("café ★ 中文", 300, single_line=True)
    src = ev.source_row_or_none(dict(SRC, excerpt="x " + FAKE))
    assert src["valid"] is False


def test_value_and_norm_consistency():
    assert ev.claim_value_or_none(-0.0) == "0.0"
    assert ev.claim_value_or_none(1e308) is None
    assert ev.norm_claim_text("４２") == ev.norm_claim_text("42")
    run = _run([{"claim_id": "c1", "text": "t", "value": "42",
                 "status": "supported",
                 "sources": [dict(SRC, excerpt="price ４２")]}])
    assert run["claims"][0]["status"] == "supported"


def test_stamps_and_reserved_identity():
    run = _run([], status="unverified", created_at="9999-01-01",
               checked_at="0001-01-01")
    assert run["created_at"] == "" and run["checked_at"] == ""
    src = ev.source_row_or_none(dict(SRC, published_at="9999-01-01"))
    assert src["published_at"] == ""
    assert ev.space_or_empty("global_legacy") == ""
    assert ev.space_or_empty("ｒｏｌｅ：admin") == ""
    assert ev.id_or_empty("role:admin") == ""


def test_prefix_masking_and_duplicates():
    claims = [{"junk": i} for i in range(250)]
    claims.append({"claim_id": "real", "text": "t",
                   "status": "unverified", "sources": []})
    run = _run(claims, status="unverified")
    assert any(c["claim_id"] == "real" for c in run["claims"])
    dup = _run([{"claim_id": "c1", "text": "a", "status": "unverified",
                 "sources": []},
                {"claim_id": "c1", "text": "b", "status": "unverified",
                 "sources": []}], status="unverified")
    assert len(dup["claims"]) == 1
    assert dup["claims"][0]["text"] == "a"
