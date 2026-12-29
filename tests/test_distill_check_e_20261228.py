"""distill-check-e guards: QP/CSS secret, invisible glyphs,
meta PII/namespace secret, shadow level/category, garbage scan."""
from src.common import distill_value as d

SECRET = "sk-" + "aB3" * 14


def test_qp_and_css_secret_long_and_short():
    assert d.secret_shaped("x " * 5000 + "=73k-" + "aB3" * 14)
    assert d.secret_shaped(r"note \73k-" + "aB3" * 14)
    assert d.secret_shaped(r"note \000073k-" + "aB3" * 14)
    assert not d.secret_shaped("path C:\\temp and password manager notes")


def test_invisible_glyphs_and_punctuation_body_meta():
    for glyph in ("\u2064", "\u2028", "\u2029", "\u034f",
                  "\U000e0041", "\u180e"):
        assert d.body_text(f"alpha{glyph} beta") is None
        assert d.meta_text(f"teach{glyph}er") is None
    assert d.body_text("!!!") is None
    assert d.body_text("42") == "42"
    assert d.body_text("café answer") == "café answer"
    assert d.body_text("family \U0001f468\u200d\U0001f469 ok")


def test_meta_pii_and_namespace_secret():
    assert d.meta_text("身份证号: 110101199001011234") is None
    assert d.meta_text("voter id: ABC123456") is None
    assert d.meta_text("teacher:" + SECRET) is None
    assert d.meta_text("seed:" + SECRET) is None
    assert d.meta_text("seed:teacher-claude") == "seed:teacher-claude"
    row = {"example_id": "ex-1", "category": "summary",
           "question": "what is alpha?", "answer": "alpha is first",
           "teacher": "t", "source_kind": "s", "source_id": "s1",
           "classification": "internal", "created_at": 1700000000,
           "origin_trace": "身份证号: 110101199001011234"}
    served = d.row_or_none(row, d.CATEGORIES, d.CATEGORY_LABELS,
                           ("public", "internal", "sensitive"))
    assert served is not None and served["origin_trace"] == ""


def test_shadow_level_and_category_spellings():
    assert d.level_or_none("topSecret") == "sensitive"
    assert d.level_or_none("top secret") == "sensitive"
    assert d.level_or_none("non-sensitive") is None
    assert d.category_or_none("email-draft", d.CATEGORY_LABELS) \
        == "email_draft"
    assert d.category_or_none("emailDraft", d.CATEGORY_LABELS) \
        == "email_draft"
    assert d.category_or_none("邮件草稿", d.CATEGORY_LABELS) \
        == "email_draft"
    assert d.category_or_none("nonsense", d.CATEGORY_LABELS) is None


def test_garbage_prefix_and_negative_zero():
    assert d.judged_indices(["x"] * 300000 + [1, 2], 10, 5) == [1, 2]
    assert d.judged_indices([2, 1, 2, 99], 10, 5) == [2, 1]
    assert repr(d.epoch_or_none(-0.0)) == "0.0"
    assert [repr(v) for v in d.judged_scores([-0.0, 1], 2)] \
        == ["0.0", "1.0"]
