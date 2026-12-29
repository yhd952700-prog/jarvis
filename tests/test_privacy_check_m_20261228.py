"""privacy-check-m: overlay/wrapped identity, bare email, case-dup
spent ledger, variant-separator secret + labelled PII in records,
leet shadow / chain-field variant record keys."""
from src.common.privacy_value import (
    has_secret_text_field, judged_key_id, judged_record,
    judged_space_id, judged_spent_map)


def test_overlay_wrapped_edge_identity_refused_bare_email_kept():
    for bad in ("a\u0336lice", "[alice]", "\u00abalice\u00bb",
                "(alice)", "alice\u2022", "alice\u3002"):
        assert judged_space_id(bad) is None, bad
        assert judged_key_id(bad) is None, bad
    assert judged_space_id("alice@example.com") == "alice@example.com"
    for keep in ("alice", "alice.bob", "mary-ann", "caf\u00e9",
                 "AT&T", "alice bob", "\u4e2d\u6587\u7a7a\u95f4"):
        assert judged_space_id(keep) == keep, keep


def test_spent_map_case_variants_one_ledger():
    spent = judged_spent_map(
        {"Alice": 0.3, "alice": 0.3, "ALICE": 0.3}, 1.0)
    assert spent is not None and len(spent) == 1
    assert abs(sum(spent.values()) - 0.9) < 1e-9
    assert judged_spent_map({"alice": 0.3, "[alice]": 0.3}, 1.0) is None


def test_variant_separator_secret_and_labelled_pii_refused():
    for bad in ("magic\u2022link " + "x" * 20,
                "invite\u2044code " + "x" * 20,
                "sk-\u5bc6" + "a" * 30,
                "s\u5bc6k-" + "a" * 30,
                "\u8eab\u4efd\u8bc1\u53f7\uff1a110101199001011234",
                "voter id: ABC123456",
                "\u53d6\u4ef6\u7801\uff1a8-3-1024"):
        assert has_secret_text_field({"note": bad}), bad
        assert judged_record(
            {"space_id": "alice", "note": bad}) is None, bad
    for keep in ("password manager notes", "token count is 5",
                 "meeting 2026 notes"):
        assert not has_secret_text_field({"note": keep}), keep
        assert judged_record(
            {"space_id": "alice", "note": keep}) is not None, keep


def test_record_leet_shadow_and_chain_variant_keys_refused():
    base = {"space_id": "alice", "note": "ok"}
    for extra in ({"4uthor": "x", "author": "y"},
                  {"prev-hash": "x"}, {"prev.hash": "x"},
                  {"h4sh": "x"}, {"[space_id]": "bob"}):
        record = dict(base)
        record.update(extra)
        assert judged_record(record) is None, extra
    assert judged_record(base) is not None
