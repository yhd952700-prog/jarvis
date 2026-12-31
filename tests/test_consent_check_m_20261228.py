"""Consent-check-m: hyphen-labelled values, bare email."""
from src.common.grant_value import (
    consent_evidence_or_none, consent_map_or_empty,
    grant_id_or_none, grant_reason_or_none, stored_grant_ids)

BAD = ["身份证号-110101199001011234", "magic_link-abc123xyz",
       "invite_code-abc123", "passw0rd", "s3cret", "t0ken",
       "信用分-750", "取件码-123456", "voter-id-abc123",
       "credit-score-750", "alarm_code-1234"]


def test_labelled_identity_refused():
    for bad in BAD:
        assert grant_id_or_none(bad) is None, bad


def test_labelled_reason_evidence_refused():
    for bad in BAD + ["信用分 750", "身份证号-110101199001011234 ok"]:
        assert grant_reason_or_none(bad) is None, bad
        assert consent_evidence_or_none(bad, 200) is None, bad


def test_bare_email_kept():
    assert grant_id_or_none("alice@example.com") == \
        "alice@example.com"
    assert stored_grant_ids(["alice@example.com"]) == \
        ["alice@example.com"]
    assert consent_map_or_empty(
        {"alice@example.com": True}) == \
        {"alice@example.com": True}


def test_labelled_garbage_prefix_no_mask():
    rows = [f"magic_link-abc{i:06d}" for i in range(10001)]
    assert stored_grant_ids(rows + ["alice"]) == ["alice"]
    cmap = {f"身份证号-{i:018d}": True for i in range(10001)}
    cmap["alice"] = True
    assert consent_map_or_empty(cmap) == {"alice": True}


def test_prose_kept():
    for good in ("alice", "café", "marketing emails",
                 "llama3:8b", "mary-ann", "token_count",
                 "author", "password manager", "magic_link"):
        assert grant_id_or_none(good) == good, good
    assert grant_reason_or_none("weekly report") == \
        "weekly report"
    assert consent_evidence_or_none("weekly report", 200) == \
        "weekly report"


def test_count_prose_kept():
    assert grant_reason_or_none("token count is 3") == \
        "token count is 3"
