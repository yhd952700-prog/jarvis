"""ci-cluster-shard20: single-word credential labels,
labelled email and judged-None record fields refuse/drop
while prose, bare email and original None keep."""
from src.common import agent_value as A
from src.common import approval_value as a
from src.common.mascot_value import _labelled_bad_text
from src.common.score_value import critique_text_or_none


def test_single_word_label_and_labelled_email_refuse():
    for bad in ("secret abc123def456", "token abc123def456",
                "my secret abc123", "email: alice@example.com"):
        assert _labelled_bad_text(bad) is True, bad
    assert critique_text_or_none("secret abc123def456") is None
    assert critique_text_or_none("token abc123def456") is None
    assert a.subject_or_none("email: alice@example.com") is None


def test_prose_bare_email_and_original_none_keep():
    for good in ("secret recipe", "token count 5",
                 "token authentication", "password manager"):
        assert _labelled_bad_text(good) is False, good
        assert critique_text_or_none(good) == good
    assert a.subject_or_none("alice@example.com") == \
        "alice@example.com"
    assert a.subject_or_none("contact alice@example.com")
    assert A.clean_record(
        {"note": "my pin is 1234", "ok": 1, "x": None}) == \
        {"ok": 1, "x": None}
    assert A.clean_record(
        {"a": {"note": "my pin is 1234", "ok": 1},
         "l": ["my pin is 1234", "hi"]}) == \
        {"a": {"ok": 1}, "l": [None, "hi"]}
