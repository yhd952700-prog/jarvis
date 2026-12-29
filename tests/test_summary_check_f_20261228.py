"""summary-check-f guards: non-ASCII/synonym/leet-reserved/variant
space second identity, labelled PII riding source/facts/counts."""
from src.common.summary_value import (
    connect_activepieces_verdict_or_none, summary_counts_or_none,
    summary_point, summary_source, summary_space,
    summary_stamp_fact, summary_status_fact)

LABELLED = (
    "身份证号-110101199001011234", "magic_link-abc123",
    "invite_code-abc123", "bank_account-12345678",
    "pin code 1234", "my pin is 1234", "credit-score-750",
    "信用分 750", "passw0rd", "magic.link.abc123",
    "credit.sc0re.750")


def test_space_second_identity_refused():
    for bad in ("human密alice", "role😀alice", "account密alice",
                "worker😀alice", "nu11", "n0ne", "undef1ned",
                "gl0bal_legacy", "alice•bob", "alice·bob"):
        assert summary_space(bad) is None, bad
    assert summary_space("alice") == "alice"
    assert summary_space("café") == "café"
    assert summary_space("alice密bob") == "alice密bob"
    assert summary_space("mary-ann") == "mary-ann"


def test_labelled_source_and_point_refused():
    for bad in LABELLED:
        assert summary_source(bad) is None, bad
        point = summary_point(
            {"space_id": "alice", "metric": "steps", "value": 1,
             "recorded_at": "2026-12-28", "source": bad},
            {"steps": ("count",)})
        assert point["source"] == "manual", bad
    assert summary_source("manual") == "manual"
    assert summary_source("alice@example.com") == \
        "alice@example.com"
    assert summary_source("token count 5") == "token count 5"
    assert summary_source("password manager") == \
        "password manager"
    assert summary_source("bank account explained") == \
        "bank account explained"


def test_labelled_facts_and_counts_never_ride():
    for bad in LABELLED:
        assert summary_status_fact(bad) == {
            "kind": "other", "value": None}, bad
        assert summary_stamp_fact(bad)["kind"] == "other", bad
        assert summary_counts_or_none(
            [{"kind": "str", "value": bad, "count": 1}]) is None, bad
        assert connect_activepieces_verdict_or_none({
            "status": bad, "status_kind": "str",
            "status_label": bad, "verified": False,
            "can_connect": True}) is None, bad
    assert summary_status_fact("connected") == {
        "kind": "str", "value": "connected"}
    assert summary_status_fact("alice@example.com") == {
        "kind": "str", "value": "alice@example.com"}
    assert summary_counts_or_none(
        [{"kind": "str", "value": "pending", "count": 1}]) == \
        {"pending": 1}
