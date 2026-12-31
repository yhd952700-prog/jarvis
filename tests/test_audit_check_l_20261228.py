"""audit-check-l: space-token/variant second identity, shadow fields."""
from src.common import audit_value as A


def test_space_token_text_message_details_export():
    for bad in ("teacher account:alice", "team nu11",
                "lead human密alice"):
        assert A.text_or_none(bad) is None
        assert A.message_or_none(bad) == "[redacted]"
        assert A.details_copy_or_none({"note": bad}) is None
        assert A.trail_details_or_none({"note": bad}) == {
            "note": "[redacted]"}
        assert A.export_redact_or_none({"note": bad}) == {
            "note": "[redacted]"}
        assert A.projection_redact({"note": bad}) == {
            "note": "[redacted]"}
    for good in ("token count 5", "bank account explained",
                 "password manager notes", "Alice Smith",
                 "modern • calm", "read:docs guide"):
        assert A.text_or_none(good) == good
        assert A.message_or_none(good) == good


def test_variant_separator_token_and_keys():
    for bad in ("alice|bob", "alice¦bob", "alice│bob",
                "alice•bob", "alice·bob"):
        assert A.token_or_none(bad) is None
        assert A.hash_chain_or_none([bad]) is None
    for good in ("alice", "auth.login", "read:docs",
                 "llama3:8b", "café", "global_legacy", "/api/v1"):
        assert A.token_or_none(good) == good
    for key in ("alice|bob", "《author》", "teacher account:alice"):
        assert A.details_copy_or_none({key: "v"}) is None
        assert A.export_redact_or_none({key: "v"}) is None
        assert A.projection_redact({key: "v"}) == {}
    assert A.details_copy_or_none({"author": "a"}) == {"author": "a"}
    assert A.hash_chain_or_none(["alice", "4lice"]) is None
    assert A.hash_chain_or_none(["alice", "bob"]) == ["alice", "bob"]


def test_shadow_fields_second_dataset():
    assert A.judged_coverage(
        {"tail_seq": 9, "【tail_seq】": 5}) is None
    assert A.judged_coverage(
        {"【tail_seq】": 5})["tail_seq"] == 5
    assert A.verdict_ok({
        "totals": {}, "counts": {"critical": 0, "warning": 0,
                                 "total": 0},
        "chain": {}, "gaps": [],
        "【counts】": {"critical": 9, "warning": 0, "total": 9},
    }) is False
    assert A.verdict_ok({
        "totals": {}, "【counts】": {"critical": 0, "warning": 0,
                                     "total": 0},
        "chain": {}, "gaps": []}) is True
    stats = A.stats_presentation(
        {"total_events": 5, "【total_events】": 99})
    assert stats["total_events"] == 0
    assert A.stats_presentation(
        {"【total_events】": 7})["total_events"] == 7


def test_breakdown_variant_rows_and_separation_vocab():
    out = A.stats_breakdown({
        "teacher account:alice": 3, "alice|bob": 2,
        "《alice》": 1, "auth.login:success": 5})
    assert out == {"auth.login:success": 5}
    verdict = A.separation_verdict_or_none(
        {"ok": True, "layout": "【separated】",
         "checks": [{"name": "data_dir", "ok": True,
                     "code": "outside"}]}, ["data_dir"])
    assert verdict["layout"] == "separated"
