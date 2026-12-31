"""Evidence-check-d: residual consistency shapes (20261227)."""
from src.common import evidence_value as ev


def src(**kw):
    d = {"source_id": "s1", "title": "T", "url": "https://example.com/a",
         "excerpt": "value is 100 units",
         "fetched_at": "2026-12-20T00:00:00+00:00",
         "stance": "supports", "kind": "web"}
    d.update(kw)
    return d


def claim(**kw):
    d = {"claim_id": "c1", "text": "x is 100", "topic": "t",
         "value": "100", "status": "supported", "sources": [src()]}
    d.update(kw)
    return d


def run(**kw):
    d = {"run_id": "r1", "space_id": "sp", "status": "supported",
         "claims": [claim()], "conflicts": [],
         "created_at": "2026-12-20T00:00:00+00:00",
         "checked_at": "2026-12-20T01:00:00+00:00"}
    d.update(kw)
    return d


def test_value_substring_of_larger_number_not_supported():
    out = ev.run_row_or_none(run(claims=[claim(sources=[
        src(excerpt="value is 1000 units")])]))
    assert out["claims"][0]["status"] == "not_found"
    assert ev.value_in_excerpt("100", "value is 100 units")
    assert ev.value_in_excerpt("1,000", "value is 1000 units")
    assert not ev.value_in_excerpt("100", "value is -100 units")
    assert not ev.value_in_excerpt("cat", "category wins")
    assert ev.value_in_excerpt("北京", "北京市发布")


def test_ancient_fetched_and_private_url_not_valid():
    assert ev.source_row_or_none(
        src(fetched_at="0001-01-01T00:00:00+00:00"))["valid"] is False
    for url in ("http://127.0.0.1/admin",
                "http://169.254.169.254/latest/meta-data/",
                "http://[::ffff:127.0.0.1]/admin",
                "http://2130706433/admin",
                "https://sub.localhost/a"):
        assert ev.source_row_or_none(src(url=url))["valid"] is False, url
    assert ev.source_row_or_none(src())["valid"] is True


def test_garbage_url_and_vocab_fail_closed():
    row = ev.source_row_or_none(src(url="javascript:alert(1)"))
    assert row["url"] == "" and row["valid"] is False
    row = ev.source_row_or_none(src(stance="contradict"))
    assert row["stance"] == "contradicts"
    out = ev.run_row_or_none(run(claims=[claim(sources=[
        src(stance="contradict")])]))
    assert out["claims"][0]["status"] == "not_found"
    row = ev.source_row_or_none(src(kind="filex"))
    assert row["kind"] == "" and row["valid"] is False
    assert ev.source_row_or_none(src(kind=""))["kind"] == "web"


def test_file_path_windows_alias_and_shadow():
    for path in ("CON.txt", "a/CON", "a.txt:evil", "a./b.txt",
                 "a /b.txt", "docs／secret.txt", "!!!/a.txt",
                 "ＣＯＮ.txt"):
        assert ev.safe_file_path_or_empty(path) == "", path
    assert ev.safe_file_path_or_empty("docs/report-2026.pdf")
    assert ev.safe_file_path_or_empty("报告/最终.txt")


def test_same_value_conflict_and_ghost_sources_rejected():
    c2 = claim(claim_id="c2", text="y is 100")
    out = ev.run_row_or_none(run(
        claims=[claim(), c2],
        conflicts=[{"topic": "t", "values": [
            {"value": "100", "claim_ids": ["c1"],
             "source_ids": ["ghost1"]},
            {"value": "100", "claim_ids": ["c2"],
             "source_ids": ["ghost2"]}]}]))
    assert out["conflicts"] == [] and out["status"] == "supported"
    c3 = claim(claim_id="c3", text="x is 200", value="200",
               sources=[src(source_id="s3",
                            excerpt="value is 200 units")])
    out = ev.run_row_or_none(run(
        claims=[claim(), c3],
        conflicts=[{"topic": "t", "values": [
            {"value": "100", "claim_ids": ["c1"],
             "source_ids": ["s1", "ghost"]},
            {"value": "200", "claim_ids": ["c3"],
             "source_ids": ["s3"]}]}]))
    assert out["status"] == "conflict"
    assert out["conflicts"][0]["values"][0]["source_ids"] == ["s1"]
    assert [c["status"] for c in out["claims"]] == [
        "conflict", "conflict"]
    assert out["counts"]["conflict"] == 2


def test_timezone_aware_stamp_consistency():
    out = ev.run_row_or_none(run(
        created_at="2026-12-20T12:00:00+09:00",
        checked_at="2026-12-20T04:00:00+00:00"))
    assert out["checked_at"] == "2026-12-20T04:00:00+00:00"
    out = ev.run_row_or_none(run(
        created_at="2026-12-20T04:00:00+00:00",
        checked_at="2026-12-20T12:00:00+09:00"))
    assert out["checked_at"] == ""
    row = ev.source_row_or_none(src(
        published_at="2026-12-25T00:00:00+00:00"))
    assert row["published_at"] == ""


def test_shadow_labels_and_duplicate_rows():
    row = ev.source_row_or_none(src(title="аdmin report",
                                    publisher="Ａｌｉｃｅ"))
    assert row["title"] == "" and row["publisher"] == "Alice"
    out = ev.run_row_or_none(run(claims=[claim(), claim(
        claim_id="c2")]))
    assert len(out["claims"]) == 1
    assert out["counts"]["supported"] == 1


def test_verdict_bool_indices_and_counts_rejected():
    sources = [{"host": "example.com", "provider": "p"}]
    claims = [{"topic": "t", "value": "100", "sources": [
        {"valid": True, "stance": "supports",
         "excerpt_contains_value": True},
        {"valid": True, "stance": "supports",
         "excerpt_contains_value": True}]}]
    verdict = {"tiers": ["primary"], "claims": [{
        "status": "supported", "guard_kind": "",
        "valid_source_indices": [False, True]}],
        "conflicts": [], "counts": {"supported": True, "conflict": 0,
                                    "not_found": 0, "unverified": 0},
        "run_status": "supported", "run_reason": ""}
    assert ev.evidence_verdict_or_none(
        verdict, sources, claims, ["t"], ["100"]) is None
    verdict["claims"][0]["valid_source_indices"] = [0, 1]
    verdict["counts"]["supported"] = 1
    assert ev.evidence_verdict_or_none(
        verdict, sources, claims, ["t"], ["100"]) is not None
