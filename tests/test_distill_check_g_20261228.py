"""distill-check-g: meta Chinese-bracket/fullwidth identity,
separator level vocabulary, backslash fold respelling."""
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


def test_meta_wrapped_fullwidth_identity_refused():
    for bad in ("【alice】", "《alice》", "「alice」",
                "alice：bob", "alice／bob", "alice－bob",
                "alice＿bob", "alice．bob", "alice＼bob",
                "teacher：claude"):
        assert dv.meta_text(bad) is None, bad
    for good in ("alice", "café", "中文标签", "资料摘要",
                 "seed:teacher-claude", "read:docs", "llama3:8b",
                 "alice@example.com", "reason: ok fine",
                 "alice密bob", "mary-ann"):
        assert dv.meta_text(good) == good, good
    served = dv.row_or_none(_row(teacher="【alice】"),
                            dv.CATEGORIES, dv.CATEGORY_LABELS, LEVELS)
    assert served is not None and served["teacher"] == ""


def test_separator_level_vocabulary_reads_true():
    for spelling in ("top:secret", "top,secret", "top;secret",
                     "top|secret", "top：secret", "top\\secret"):
        assert dv.level_or_none(spelling) == "sensitive", spelling
    assert dv.level_or_none("non-sensitive") is None
    assert dv.level_or_none("system") is None
    assert dv.level_or_none("机密") == "sensitive"


def test_backslash_fold_one_item():
    assert dv.exam_fold("alpha\\beta") == dv.exam_fold("alpha beta")
    assert dv.keywords_or_none(
        ["alpha beta", "alpha\\beta"]) == ["alpha beta"]
    assert dv.exam_fold("a+b") == "a+b"
    assert "1.2.3" in dv.exam_fold("version 1.2.3")
    assert dv.category_or_none(
        "email\\draft", dv.CATEGORY_LABELS) == "email_draft"
    assert dv.training_role_or_none("us\\er") == "user"
