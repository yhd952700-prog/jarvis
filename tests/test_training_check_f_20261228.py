"""training-check-f guards: labelled bank/pin/PII answer and
meta leak, bare email refused, dot/slash/wrapped vocabulary,
slash/space shadow keys, synonym-namespace source identity."""
from src.ai.distill import sanitize_text
from src.ai.distill_finetune import export_dataset
from src.common.distill_value import (
    CATEGORY_LABELS, category_or_none, level_or_none, meta_text,
    row_or_none, training_example_or_none, training_role_or_none)

BASE = dict(example_id="ex-1", category="summary",
            question="How to summarise a report clearly?",
            answer="Read it, note key points, write a short summary.",
            classification="internal", created_at=1700000000)


def _row(**kw):
    row = dict(BASE)
    row.update(kw)
    return row


def _served(row):
    return row_or_none(row, CATEGORY_LABELS, CATEGORY_LABELS,
                       ("public", "internal"))


class _Fake:
    def __init__(self, rows):
        self._rows = rows

    def list_examples(self, limit=100000):
        return list(self._rows)


LABELLED = (
    "bank_account-123456789", "account_number-123456",
    "national_id-123456", "ssh_key-abcdef123456",
    "pin code 1234", "my pin is 1234", "credit-score-750",
    "信用分 750", "magic.link.abcdef123456",
    "magic/link/abcdef123456", "passw0rd-abcdef",
    "身份证号-110101199001011234")


def test_labelled_bank_pin_pii_never_trains_serves_or_meta():
    for bad in LABELLED:
        assert training_example_or_none(
            _row(answer=f"Use {bad} to finish.")) is None, bad
        assert _served(_row(answer=f"Use {bad} to finish.")) is None, bad
        assert _served(_row(question=f"What is {bad}?")) is None, bad
        assert meta_text(f"teacher {bad}") is None, bad
        assert _served(_row(teacher=f"teacher {bad}")) is None, bad
    leak = _row(answer="Use bank_account-123456789 to finish.")
    assert export_dataset(_Fake([leak]))["count"] == 0
    # prose keeps
    assert training_example_or_none(_row(
        answer="Bank account explained, pin count is 3.")) is not None
    assert meta_text("password manager") == "password manager"
    assert sanitize_text("Use bank_account-123456789 done")[1] >= 1
    # sanitize still redacts body email PII by design


def test_bare_email_keeps_labelled_email_refuses():
    assert training_example_or_none(
        _row(answer="alice@example.com")) is not None
    assert _served(_row(answer="alice@example.com")) is not None
    assert meta_text("alice@example.com") == "alice@example.com"
    assert _served(_row(teacher="alice@example.com")) is not None
    assert training_example_or_none(
        _row(answer="email: alice@example.com")) is None


def test_dot_slash_wrapped_vocabulary_reads_true_word():
    assert level_or_none("top.secret") == "sensitive"
    assert level_or_none("top/secret") == "sensitive"
    assert level_or_none("【敏感】") == "sensitive"
    assert level_or_none("【sensitive】") == "sensitive"
    assert category_or_none("email.draft", CATEGORY_LABELS) == \
        "email_draft"
    assert category_or_none("email/draft", CATEGORY_LABELS) == \
        "email_draft"
    assert category_or_none("【summary】", CATEGORY_LABELS) == "summary"
    assert training_role_or_none("【user】") == "user"
    assert level_or_none("nonsense") is None
    assert category_or_none("nonsense", CATEGORY_LABELS) is None


def test_slash_space_shadow_keys_are_second_payload():
    for key in ("classification/", "classificatio n",
                "example/id", "created at"):
        row = _row()
        row[key] = "sensitive"
        assert training_example_or_none(row) is None, key
        assert _served(row) is None, key
    row = _row()
    row["note"] = "ordinary extra"
    assert training_example_or_none(row) is not None


def test_synonym_namespace_source_id_never_serves():
    for bad in ("account:alice", "person:alice", "human密alice",
                "role😀alice", "nu11", "gl0bal_legacy"):
        assert _served(_row(source_id=bad)) is None, bad
    for good in ("seed-1-summary", "turn-3", "chat:123",
                 "alice/bob", "alice@example.com"):
        assert _served(_row(source_id=good)) is not None, good
