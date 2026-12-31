"""score-check-e: space-token namespace/leet, wrapped and
fullwidth-separator identity, glued PII metadata keys (20261228)."""
import time

from src.common.score_value import (
    critique_fields_judged, entry_fields_judged, feedback_id_or_none)


def test_space_token_namespace_leet_identity_refused():
    for bad in ("teacher account:alice", "lead human密alice",
                "team nu11", "team gl0bal_legacy",
                "team taxid123456"):
        assert feedback_id_or_none(bad) is None, bad
    for good in ("Alice Smith", "read:docs guide", "café ★",
                 "Acme Corp", "null corp", "account manager",
                 "alice@example.com", "token_count"):
        assert feedback_id_or_none(good) == good, good


def test_wrapped_and_fullwidth_separator_identity_refused():
    for bad in ("【alice】", "《alice》", "「alice」", "〔alice〕",
                "lead 【alice】", "alice：bob", "alice－bob",
                "alice＿bob", "team alice：bob"):
        assert feedback_id_or_none(bad) is None, bad
    for good in ("alice", "café", "mary-ann", "a_b", "a.b",
                 "资料", "llama3:8b"):
        assert feedback_id_or_none(good) == good, good


def test_known_dimension_wrapped_space_refused():
    assert critique_fields_judged(
        0.5, [("【quality】", 0.5, "ok")], "s", [], [], [],
        {"【quality】"}) is None
    assert critique_fields_judged(
        0.5, [("team nu11", 0.5, "ok")], "s", [], [], [],
        {"team nu11"}) is None
    judged = critique_fields_judged(
        0.5, [("quality", 0.5, "ok")], "s", [], [], [],
        {"quality"})
    assert judged["scores"] == [("quality", 0.5, "ok")]


def test_metadata_glued_pii_keys_refused():
    now = time.time()
    for meta in ({"taxid": "x"}, {"driverlicense": "x"},
                 {"socialsecurity": "x"}, {"creditcard": "x"}):
        assert entry_fields_judged(
            "e1", 1, "critique", "ok", meta, now,
            {"critique"}) is None, meta
    judged = entry_fields_judged(
        "e1", 1, "critique", "ok",
        {"author": "a", "token_count": 3, "country_code": "HK"},
        now, {"critique"})
    assert judged["metadata"] == {
        "author": "a", "token_count": 3, "country_code": "HK"}
