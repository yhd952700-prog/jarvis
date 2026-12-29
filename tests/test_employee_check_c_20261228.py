"""employee-check-c guards: namespace/labelled/shadow shapes."""
from src.ai.employee import Employee
from src.common.agent_value import (
    bounded_text, clean_record, entries_or_empty, goal_text_or_none,
    key_or_none, last_activity_clean, outcome_judged, prompts_clean,
    response_clean, risk_or_none, run_id_or_none)


class _P:
    def generate_with_retry(self, prompt, **kw):
        return "ok"


def _emp(**kw):
    kw.setdefault("agent_count", 1)
    return Employee("alice", provider=_P(),
                    enable_observability=False, **kw)


def test_entries_namespace_wrapped_reserved_labelled_refused():
    assert entries_or_empty([
        "read", "account:read", "human密read", "account密read",
        "【read】", "nu11", "gl0bal_legacy",
        "bank_account-123456", "my pin is 1234",
        "teacher account:alice", "team nu11",
        "alice@example.com", "AT&T", "100% coverage", "café",
        "read:docs", "llama3:8b", "bank account explained",
    ]) == ["read", "alice@example.com", "AT&T", "100% coverage",
           "café", "read:docs", "llama3:8b",
           "bank account explained"]


def test_prompts_and_key_shadow_refused():
    assert prompts_clean({
        "general": "one", "account:general": "two",
        "【general】": "three", "nu11": "x",
        "bank_account-123456": "y",
        "alice@example.com": "z"}) == {
            "general": "one", "alice@example.com": "z"}
    assert key_or_none("author") == "author"
    assert key_or_none("account:author") is None
    assert key_or_none("human密author") is None
    assert key_or_none("【author】") is None
    assert key_or_none("nu11") is None
    assert run_id_or_none("run-1") == "run-1"
    assert run_id_or_none("account:run1") is None
    assert run_id_or_none("nu11") is None


def test_labelled_text_refused_prose_keeps():
    for text in ("bank_account-123456", "pin code 1234",
                 "my pin is 1234", "credit-score-750",
                 "信用分 750", "magic.link.abc123"):
        assert bounded_text(text) == "", text
        assert goal_text_or_none(text) is None, text
    for text in ("alice@example.com", "bank account explained",
                 "token count 5", "password manager",
                 "version 1.2.3", "docs/guide"):
        assert bounded_text(text) == text, text
    e = _emp(role_description="my pin is 1234")
    assert e.role_description == ""
    t = e.add_task("my pin is 1234")
    assert e.tasks[t].description == ""
    e.record_activity("bank_account-123456", "completed")
    assert e.last_activity["description"] == ""


def test_outcome_and_risk_shadow_reads_true_word():
    assert outcome_judged("【completed】") == "completed"
    assert outcome_judged("compl3ted") == "completed"
    assert outcome_judged("c.ompleted") == "completed"
    assert outcome_judged("garbage") == ""
    assert last_activity_clean(
        {"description": "x", "outcome": "【failed】"}) == {
            "description": "x", "outcome": "failed"}
    e = _emp()
    e.record_activity("did", "【completed】")
    assert e.current_status() == "completed"
    assert risk_or_none("【HIGH】") == "HIGH"
    assert risk_or_none("H1GH") == "HIGH"
    assert risk_or_none("h.igh") == "HIGH"
    assert risk_or_none("garbage") is None


def test_record_secret_and_shadow_keys_dropped():
    assert clean_record({
        "bank_account": "123456", "pin_code": "1234",
        "author": "y", "account:author": "x", "4uthor": "z",
        "token_count": 5, "country_code": "HK"}) == {
            "author": "y", "token_count": 5, "country_code": "HK"}
    assert response_clean("my pin is 1234") is None
    assert response_clean(
        {"bank_account": "123456", "text": "done"}) == {
            "text": "done"}
    assert response_clean("alice@example.com") == "alice@example.com"
