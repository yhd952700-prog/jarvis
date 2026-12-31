"""distill-check-f: meta shadow identity, dot/slash fold,
leet compound level, dot/slash role, punctuation shadow keys."""
from src.common import distill_value as dv

LEVELS = ("public", "internal", "sensitive")


def _row(**over):
    row = dict(example_id="ex-1", category="summary",
               question="What is alpha?", answer="Alpha is first.",
               teacher="alice", source_kind="chat",
               source_id="src-1", classification="internal",
               created_at=1700000000)
    row.update(over)
    return row


def test_meta_shadow_identity_refused():
    for bad in ("\u0430lice", "\uff41lice", "a\u0336lice",
                "alice\u200d", "alice\ufe0f", "account:alice",
                "person:alice", "human\u5bc6alice", "nu11",
                "gl0bal_legacy"):
        assert dv.meta_text(bad) is None, bad
    for good in ("alice", "Alice Smith", "café", "Москва",
                 "中文标签", "seed:teacher-claude", "read:docs",
                 "llama3:8b", "alice@example.com"):
        assert dv.meta_text(good) == good, good
    served = dv.row_or_none(_row(teacher="account:alice"),
                            dv.CATEGORIES, dv.CATEGORY_LABELS, LEVELS)
    assert served is not None and served["teacher"] == ""


def test_dot_slash_separator_fold_one_item():
    assert dv.exam_fold("well.known") == dv.exam_fold("well known")
    assert dv.exam_fold("alpha/beta") == dv.exam_fold("alpha beta")
    assert dv.keywords_or_none(
        ["well.known", "well known", "alpha/beta",
         "alpha beta"]) == ["well.known", "alpha/beta"]
    # decimals / versions keep their dot
    assert "1.2.3" in dv.exam_fold("version 1.2.3")
    assert dv.exam_fold("a=20b") == "a=20b"


def test_leet_compound_level_and_dot_slash_role():
    assert dv.level_or_none("top s3cret") == "sensitive"
    assert dv.level_or_none("top-s3cret") == "sensitive"
    assert dv.level_or_none("non-sensitive") is None
    assert dv.training_role_or_none("us.er") == "user"
    assert dv.training_role_or_none("us/er") == "user"
    assert dv.training_role_or_none("system") is None


def test_punctuation_shadow_key_refused():
    for key in ("classification#", "classification?",
                "classification!", "@classification",
                "class#ification"):
        row = _row()
        row[key] = "sensitive"
        assert dv.row_or_none(row, dv.CATEGORIES,
                              dv.CATEGORY_LABELS, LEVELS) is None, key
    row = _row()
    row["note#1"] = "ordinary extra keeps"
    assert dv.row_or_none(row, dv.CATEGORIES,
                          dv.CATEGORY_LABELS, LEVELS) is not None
