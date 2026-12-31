"""schedule-check-k: synonym namespace second identity, labelled
bank/pin/PII riding display/payload, payload PII keys, wrapped/
leet status unknown, leet shadow name rows."""
from src.common import scheduler_value as s

LABELLED = [
    "bank_account-123456", "pin code 1234", "my pin is 1234",
    "magic_link-abc123", "credit-score-750", "信用分 750",
    "身份证号-110101199001011234", "magic.link.abc123",
    "passw0rd",
]
PROSE = ["pin count is 3", "bank account explained",
         "token count 5", "password manager notes",
         "alice@example.com", "100% coverage, fish & chips"]


def test_synonym_namespace_second_identity_refused():
    for ident in ("account:alice", "person:alice", "worker:alice",
                  "identity:alice", "4ccount:alice",
                  "bank_account-123456", "magic_link-abc123",
                  "passw0rd"):
        assert s.judged_job_identity(ident, 200) is None, ident
        assert s.label_or_empty(ident) == "", ident
    assert s.name_list(["alice", "account:alice"]) == ["alice"]
    for keep in ("alice", "llama3:8b", "read:docs", "café",
                 "mary-ann", "alice@example.com",
                 "jarvis.backup.daily"):
        assert s.judged_job_identity(keep, 200) == keep, keep


def test_labelled_bank_pin_pii_never_rides_display():
    for text in LABELLED:
        assert s.presentation_text(text) == "", text
        assert s.event_title_or_empty(text) == "", text
        assert s.judged_error_text(text) == \
            "error details withheld", text
        assert s.judged_cron_outcome(
            {"cron": "0 9 * * *", "description": text}) is None
        assert s.filter_matches(
            {"filters": {"a": text}}, {"a": text}) is False
    row = [1, "k", "n", "{}", "running", None, 0, 3,
           "bank_account-123456", None, "2026-12-27T00:00:00",
           None, None, None, 60, 0, "space", 0]
    assert s.job_fields_or_none(row)["last_error"] is None
    for keep in PROSE:
        assert s.presentation_text(keep) == keep, keep
    assert s.filter_matches(
        {"filters": {"a": "alice@example.com"}},
        {"a": "alice@example.com"}) is True


def test_payload_pii_keys_and_labelled_values_dropped():
    judged = s.judged_payload_dict({
        "bank_account": "123", "pin_code": "1234",
        "ssh_key": "x", "voter_id": "1", "credit_score": 750,
        "magic_link": "x", "passw0rd": "x", "author": "alice",
        "token_count": 5, "country_code": "HK",
        "note": "bank_account-123456",
        "note2": "my pin is 1234",
        "email": "alice@example.com",
        "nested": {"bank_account": "1", "ok": 2}})
    # schedule-check-l: token_count keep face restored
    # (upstream secret-key shape had dropped it);
    # bare-email identity keeps.
    assert judged == {
        "author": "alice", "token_count": 5,
        "country_code": "HK", "note": None, "note2": None,
        "email": "alice@example.com", "nested": {"ok": 2}}
    assert s.judged_schedule_params(
        {"bank_account": "1", "author": "alice",
         "note": "bank_account-123"}) == {
             "author": "alice", "note": None}


def test_wrapped_leet_status_reads_true_word():
    for spelling in ("[pending]", "p3nding", "pending。",
                     "【pending】", "PENDING"):
        assert s.canonical_job_status(spelling) == "pending"
    assert s.canonical_job_status("runn1ng") == "running"
    assert s.canonical_job_status("retry-wait") is None or \
        s.canonical_job_status("retry-wait") == "retry_wait"
    assert s.canonical_job_status("garbage") is None
    assert s.stats_dict(
        {"[pending]": 2, "p3nding": 3, "pending": 1}) == {
            "pending": 6}


def test_leet_shadow_name_rows_one_identity():
    assert s.name_list(["alice", "4lice"]) == ["alice"]
    assert s.name_list(["alice", "mary-ann", "maryann"]) == [
        "alice", "mary-ann", "maryann"]
    assert s.expired_run_ids(["alice", "4lice"]) == ["alice"]
    rows = s.trigger_rows(
        [{"trigger_key": "alice"}, {"trigger_key": "4lice"}])
    assert rows == [{"trigger_key": "alice"}]
