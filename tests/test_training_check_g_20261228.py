"""training-check-g guards: variant-separator level, wrapped
category label, wrapped/variant/spaced-namespace meta and
source identity, spaced-leet/dot labelled answer, wrapped
example identity."""
from src.common.distill_value import (
    CATEGORY_LABELS, category_or_none, level_or_none, meta_text,
    row_or_none, training_example_or_none)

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


def test_variant_level_and_wrapped_category_label_read_true():
    for bad in ("top•secret", "top·secret", "top。secret"):
        assert level_or_none(bad) == "sensitive", bad
    assert category_or_none("【资料摘要】", CATEGORY_LABELS) == "summary"
    assert category_or_none("[资料摘要]", CATEGORY_LABELS) == "summary"
    assert level_or_none("nonsense") is None
    assert category_or_none("nonsense", CATEGORY_LABELS) is None


def test_wrapped_variant_spaced_namespace_meta_refuses():
    for bad in ("【alice】", "[alice]", "alice•bob", "alice·bob",
                "teacher account:alice", "account:alice smith"):
        assert meta_text(bad) is None, bad
        # teacher read-cleans to "" (distill-f contract);
        # source_id second identity refuses the whole row
        assert _served(_row(teacher=bad))["teacher"] == "", bad
        assert _served(_row(source_id=bad)) is None, bad
    for good in ("Alice Smith", "café", "seed:teacher-claude",
                 "read:docs", "password manager", "alice@example.com"):
        assert meta_text(good) == good, good
    assert _served(_row(source_id="seed-1-summary")) is not None


def test_spaced_leet_dot_labelled_never_trains_or_meta():
    for bad in ("credit sc0re 750", "my.pin.is.1234",
                "magic_1ink abcdef123456"):
        assert training_example_or_none(
            _row(answer=f"Use {bad} done.")) is None, bad
        assert _served(_row(answer=f"Use {bad} done.")) is None, bad
        assert meta_text(bad) is None, bad
    assert training_example_or_none(_row(
        answer="Version 1.2.3, pin count is 3.")) is not None


def test_wrapped_example_identity_refuses():
    for bad in ("【ex-1】", "「ex-1」"):
        assert training_example_or_none(
            _row(example_id=bad)) is None, bad
        assert _served(_row(example_id=bad)) is None, bad
    assert training_example_or_none(_row()) is not None
