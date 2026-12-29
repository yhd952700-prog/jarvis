"""report-check-k guards: synonym/non-ASCII namespace and
leet-reserved second identities, labelled PII/bank-pin text,
bare-email refusal, wrapped/leet vocab, leet shadow dedup."""
from src.common import report_value as R


def test_synonym_namespace_second_identity_refused():
    bad = [f"{h}:alice" for h in (
        "account", "person", "identity", "contact", "operator",
        "sender", "author", "creator", "approver", "reviewer",
        "manager", "leader", "staff", "worker")]
    bad += ["human\u5bc6alice", "role\U0001f600alice", "nu11",
            "n0ne", "undef1ned", "gl0bal_legacy",
            "alice\u2022bob", "alice\u2044bob"]
    for item in bad:
        assert R.judged_report_identity(item) == "", item
    assert R.report_text_list(["alice", *bad]) == ["alice"]
    for keep in ("alice", "read:docs", "llama3:8b", "café",
                 "memory.search", "mary-ann"):
        assert R.judged_report_identity(keep) == keep, keep


def test_labelled_pii_never_rides_report_text():
    bad = ["身份证号-110101199001011234", "magic_link-abc123xyz",
           "invite_code-abc123", "bank_account-6222021234567890",
           "pin code 1234", "my pin is 1234",
           "credit-score-750", "信用分 750", "passw0rd",
           "s3cret", "t0ken"]
    for item in bad:
        assert R.report_text(item) == "", item
        assert R.judged_report_title(item) == "", item
        assert R.judged_report_cell(item) == "", item
    for keep in ("token count 5", "password manager notes",
                 "bank account explained", "magic_link",
                 "Weekly report summary"):
        assert R.report_text(keep) == keep, keep


def test_bare_email_identity_keeps():
    assert R.report_text("alice@example.com") == \
        "alice@example.com"
    assert R.judged_report_identity("alice@example.com") == \
        "alice@example.com"
    assert R.judged_report_cell("alice@example.com") == \
        "alice@example.com"
    assert R.report_text_list(
        ["alice@example.com", "memory.search"]) == \
        ["alice@example.com", "memory.search"]


def test_wrapped_leet_vocab_reads_true_word():
    vocab = ("pending", "completed", "approved")
    assert R.judged_report_vocab("[pending]", vocab) == "pending"
    assert R.judged_report_vocab("pending\u3002", vocab) == "pending"
    assert R.judged_report_vocab("[approved]", vocab) == "approved"
    assert R.judged_report_vocab("appr0ved", vocab) == "approved"
    assert R.judged_report_vocab("completed", vocab) == "completed"
    assert R.judged_report_vocab("garbage", vocab) == ""


def test_leet_shadow_rows_dedup_one_identity():
    assert R.report_mapping(
        {"alice": 1, "4lice": 2, "bob": 3}) == \
        {"alice": 1, "bob": 3}
    assert R.report_text_list(["alice", "4lice", "bob"]) == \
        ["alice", "bob"]
    # Separator spellings stay distinct identities.
    assert R.report_text_list(["mary-ann", "maryann"]) == \
        ["mary-ann", "maryann"]
