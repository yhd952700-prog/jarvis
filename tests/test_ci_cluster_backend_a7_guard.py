"""ci-cluster-backend-A7: a single trailing digit on a compound
topic name is a version/index, not a labelled PII value.

The glued-label judgement read pytest tmp dir names such as
``test_commit_default_name_write0`` as labelled PII (prefix carries
a ``name`` token + word tail glued to one digit), so first-run
commit refused its own data directory. Known labels and numeric
values still refuse via the squashed-label loop.
"""
from src.common.key_value import judged_key_path


def test_compound_topic_single_digit_tail_kept():
    for good in ("test_commit_default_name_write0", "file_name_v2",
                 "test_card_short_number_masked0", "name_write0",
                 "full_name_john2", "password-manager.txt",
                 "notes.txt"):
        assert judged_key_path(good) is not None, good
    assert judged_key_path(
        "/tmp/pytest-of-user/pytest-0/"
        "test_commit_default_name_write0/data") is not None


def test_known_labels_and_numeric_values_still_refused():
    for bad in ("credit_score750", "credit_score7",
                "bank_account123456", "bank_account1",
                "magic_linkabc123", "magic_link1",
                "magic_link-abc123.txt",
                "身份证号-110101199001011234"):
        assert judged_key_path(bad) is None, bad
