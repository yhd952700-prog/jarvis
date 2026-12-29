"""exam-check-f: residual exam shapes (20261228).

Leet respellings were second items in the evaluator and leet
keywords could never match a canonical answer, beside the leet
category spelling that already read true; Cf/Zl/Zp/tag glyphs
rode the question text sample/payload faces refuse; an exam
item carrying an extra api_key/error payload or a wrapped /
variant-tail shadow key beside the exact key was silently
swallowed; a wrapped question/keyword respelling inflated
total and could never match.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.common import distill_value as dv

GOOD = lambda q: "alpha beta gamma"  # noqa: E731


def _run(items, **kw):
    kw.setdefault("student_cost_per_item", 0.1)
    kw.setdefault("teacher_cost_per_item", 1.0)
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=GOOD, teacher_fn=GOOD, **kw)


def _item(q="alpha?", src="s1", kw=("alpha",), cat="summary"):
    return {"question": q, "expected_keywords": list(kw),
            "source_example_id": src, "category": cat}


def test_leet_respelling_is_one_item_and_keyword_matches():
    rep = _run([_item(), _item(q="4lpha?", src="s2")])
    assert rep["total"] == 1 and rep["passed"] is True
    rep = _run([_item(src="alice"),
                _item(q="beta?", src="@lice", kw=("beta",))])
    assert rep["total"] == 1
    assert _answer_passes("alpha", ["4lpha"]) is True
    assert _answer_passes("4lpha", ["alpha"]) is True
    assert dv.keywords_or_none(["alpha", "4lpha"]) == ["alpha"]
    # Pure-number / equation / model spellings keep.
    assert dv.exam_fold("a=20b") == "a=20b"
    assert dv.exam_fold("100% coverage") == "100% coverage"
    assert dv.exam_fold("version 101") == "version 101"
    assert _answer_passes("version 2", ["2"]) is True


def test_invisible_format_glyphs_refused():
    for glyph in ("\u2064", "\u180e", "\u2028", "\u2029",
                  "\u061c", "\U000e0061", "\u034f"):
        assert dv.exam_text_or_none(f"alpha{glyph}?") is None, repr(glyph)
        assert dv.keywords_or_none([f"alpha{glyph}"]) is None
    assert _run([_item(q="alpha\u2064?")])["total"] == 0
    # ZWJ emoji / variation selector / Persian ZWNJ keep.
    assert dv.exam_text_or_none("family 👨‍👩‍👧?") is not None
    assert dv.exam_text_or_none("alpha️?") is not None
    assert dv.exam_text_or_none("می‌خواهم?") is not None


def test_extra_and_shadow_item_keys_refused():
    for extra in ({"api_key": "sk-secretvalue123"},
                  {"error": "boom"},
                  {"[question]": "beta?"},
                  {"question。": "beta?"},
                  {"expectedKeywords": ["beta"]}):
        item = _item()
        item.update(extra)
        assert _run([item])["total"] == 0, extra
    assert _run([_item()])["total"] == 1
    item = _item()
    del item["category"], item["source_example_id"]
    assert _run([item])["total"] == 1


def test_wrapped_respelling_is_one_item_and_keyword_matches():
    rep = _run([_item(), _item(q="[alpha?]", src="s2")])
    assert rep["total"] == 1
    rep = _run([_item(), _item(q="alpha ?", src="s2")])
    assert rep["total"] == 1
    assert _answer_passes("alpha", ["[alpha]"]) is True
    assert _answer_passes("[alpha]", ["alpha"]) is True
