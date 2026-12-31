"""Org check residual guards 2026-12-28 (org-check-d).

Wrapped/variant-separator email local parts posed beside the
bare identity while org_id refused the same spellings;
1-as-i leet kind read the fallback enum; no-separator
labelled PII (信用分750 / credit-score750 / magic-link<value>)
rode title/label and the stored-text read face; an evil dict
subclass crashed the core match verdict.
"""


def test_org_email_local_no_wrapped_second_identity():
    from src.common.org_value import org_email_input
    for bad in (
            "【alice】@example.com", "《alice》@example.com",
            "[alice]@example.com", "alice。bob@example.com",
            "alice•bob@example.com", "alice·bob@example.com",
            "alice⁄bob@example.com"):
        assert org_email_input(bad) is None, bad
    for good in ("alice@example.com", "alice.bob@example.com",
                 "alice+tag@example.com", "alice_bob@example.com",
                 "café@example.com"):
        assert org_email_input(good) == good, good


def test_org_kind_leet_one_as_i_reads_true_word():
    from src.common.org_value import org_kind, org_subject_type
    assert org_kind("pos1tion") == "position"
    assert org_kind("bus1ness_unit") == "business_unit"
    assert org_kind("bus1ness-unit") == "business_unit"
    assert org_kind("garbage") == "department"
    assert org_subject_type("garbage") == "employee"
    assert org_kind("team") == "team"
    assert org_kind("position") == "position"


def test_org_title_text_no_separator_labelled_pii():
    from src.common.org_value import (
        org_label_or_none, org_text, org_title_or_none)
    for bad in (
            "信用分750", "credit-score750", "credit score750",
            "magic-linkabc123", "magic_linkabc123"):
        assert org_title_or_none(bad) is None, bad
        assert org_label_or_none(bad) is None, bad
        assert org_text(bad, 200) == "", bad
    for good in ("Sales Team", "token count 5",
                 "password manager", "bank account explained",
                 "credit score explained",
                 "alice@example.com"):
        assert org_title_or_none(good) == good, good
    # Stored-text read face already read token-count prose
    # empty before this batch; the rest keep verbatim.
    for good in ("Sales Team", "password manager",
                 "bank account explained",
                 "credit score explained",
                 "alice@example.com"):
        assert org_text(good, 200) == good, good


def test_org_matches_evil_dict_no_crash():
    from src.common.org_value import org_matches

    class EvilDict(dict):
        def get(self, *a, **k):
            raise RuntimeError("boom")

    assert org_matches(EvilDict(matches=True)) is False
    assert org_matches({"matches": True}) is True
    assert org_matches({"matches": 1}) is False
    assert org_matches(None) is False
