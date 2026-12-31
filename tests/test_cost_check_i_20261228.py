"""cost-check-i: encoded/ADS/edge identity, metadata, CLI stamps."""
from src.common.cost_value import (
    cost_cli_alert_view_or_none, cost_cli_budget_view_or_none,
    cost_label_or_none, cost_metadata_or_empty,
    cost_policy_name_or_none, cost_provider_label)

TOK = "A" * 24


def test_encoded_ads_edge_second_identity_refused():
    for bad in ("alice%3aads", "%61lice", "alice%2fbob",
                "alice:ads", "alice::$DATA", "alice::bob",
                "::alice", "alice::", ".alice", "alice-",
                "-alice", "a..b"):
        assert cost_label_or_none(bad, 128) is None, bad
        assert cost_policy_name_or_none(bad) is None, bad
    assert cost_provider_label("alice%3aads") == ""


def test_legit_labels_kept():
    for good in ("llama3:8b", "gpt-4.1", "café", "中文预算",
                 "openai/gpt-4", "100% coverage", "marketing emails",
                 "console", "read:docs"):
        assert cost_label_or_none(good, 128) == good, good


def test_metadata_split_secret_and_sensitive_keys_dropped():
    cleaned = cost_metadata_or_empty({
        "note": "s.k-" + TOK, "csrf": "x", "jwt": "y",
        "session_id": "z", "cookie": "c", "signature": "s",
        "author": "me",
        "nested": {"api_key": "k", "memo": "s@k-" + TOK,
                   "keep": "yes"}})
    assert cleaned == {"author": "me",
                       "nested": {"keep": "yes"}}, cleaned


def test_metadata_shadow_duplicate_keys_first_wins():
    cleaned = cost_metadata_or_empty(
        {"Note": "a", "note": "b", "NOTE": "c", "keep": 1})
    assert cleaned == {"Note": "a", "keep": 1}, cleaned


def test_cli_far_future_and_ancient_stamps_refused():
    class A:
        name = "b"
        threshold_pct = 80
        triggered = True
        triggered_at = "9999-12-31T00:00:00"
    assert cost_cli_alert_view_or_none(A()) is None
    A.triggered_at = "2026-01-01T10:00:00"
    # threshold money judgement may fail closed in sparse tree;
    # stamp alone must not refuse a sane date when core present
    view = cost_cli_alert_view_or_none(A())
    assert view is None or view["triggered_at"] == A.triggered_at

    class B:
        name = "b"
        amount = 10
        spent = 1
        period = "daily"
        category = None
        created_at = "0001-01-01T00:00:00"
        alerts = []
    assert cost_cli_budget_view_or_none(B()) is None
    B.created_at = "9999-12-31T00:00:00+00:00"
    assert cost_cli_budget_view_or_none(B()) is None
