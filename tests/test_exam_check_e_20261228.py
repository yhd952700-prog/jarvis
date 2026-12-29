"""exam-check-e: residual exam shapes (20261228).

QP respellings were second items in the evaluator while the
evidence face decoded them to one, and QP keywords could never
match a canonical answer; variant punctuation respellings
inflated total and posed as second source identities beside
wrapped-reserved placeholders; a nonsense category was
laundered to None and passed beside canonical categories the
evidence face refuses; punctuation-only questions/keywords
passed a content-free exam; LRM/interlinear glyphs rode the
question text other faces refuse.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.common import distill_value as dv
from src.common.job_value import exam_report_or_none

GOOD = lambda q: "alpha beta gamma"  # noqa: E731


def _run(items, **kw):
    kw.setdefault("student_cost_per_item", 0.1)
    kw.setdefault("teacher_cost_per_item", 1.0)
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=GOOD, teacher_fn=GOOD, **kw)


def _item(q="alpha?", src="s1", kw=("alpha",), cat="summary"):
    return {"question": q, "expected_keywords": list(kw),
            "source_example_id": src, "category": cat}


def test_qp_respelling_is_one_item_and_keyword_matches():
    rep = _run([_item(), _item(q="alph=61?", src="s2")])
    assert rep["total"] == 1 and rep["passed"] is True
    assert exam_report_or_none(rep) is not None
    assert _answer_passes("alpha", ["alph=61"]) is True
    assert dv.category_or_none("summ=61ry", dv.CATEGORIES) == "summary"
    # Equation/prose spellings keep: =20 is not an identity letter.
    assert dv.exam_fold("a=20b") == "a=20b"
    assert dv.exam_fold("100% coverage") == "100% coverage"


def test_variant_punctuation_one_item_identity_refused():
    rep = _run([_item(q="well-known?"),
                _item(q="well‐known?", src="s2")])
    assert rep["total"] == 1
    rep = _run([_item(q="alpha."), _item(q="alpha。", src="s2")])
    assert rep["total"] == 1
    for src in ("alice‐bob", "alice⁄bob", "agent∶alice",
                "alice•bob", "alice·bob", "=61lice", "%61lice",
                "alice\\bob", "«null»", "[null]", "(none)"):
        assert dv.exam_text_or_none(src, 128, identity=True) is None, src
    for src in ("s1", "alice.bob", "mary-ann", "café",
                "llama3:8b", "alice/bob", "AT&T", "a=b"):
        assert dv.exam_text_or_none(src, 128, identity=True) == src, src


def test_nonsense_category_not_laundered_to_none():
    rep = _run([_item(cat="nonsense")])
    assert rep["total"] == 0 and rep["passed"] is False
    # exam-check-g 配套: distill-check-e judged the canonical
    # Chinese label the one category (label respelling), so
    # 资料摘要 counts as summary beside summ=61ry; nonsense
    # above still refuses.
    rep = _run([_item(cat="资料摘要")])
    assert rep["total"] == 1
    assert rep["results"][0]["category"] == "summary"
    rep = _run([_item(cat="summ=61ry")])
    assert rep["total"] == 1
    assert rep["results"][0]["category"] == "summary"
    item = _item()
    del item["category"]
    assert _run([item])["total"] == 1


def test_punctuation_only_is_no_exam_item():
    for text in ("?", "!", "。", "...", "---"):
        assert dv.exam_text_or_none(text) is None, text
        assert dv.keywords_or_none([text]) is None, text
    assert dv.exam_text_or_none("---", 128, identity=True) is None
    assert _run([_item(q="?", kw=("!",))])["total"] == 0
    assert _answer_passes("hello!", ["!"]) is False
    # Real points keep: CJK, digit and emoji keywords.
    assert _answer_passes("资料摘要完成", ["摘要"]) is True
    assert _answer_passes("version 2", ["2"]) is True
    assert _answer_passes("hi \U0001f600", ["\U0001f600"]) is True


def test_bidi_interlinear_glyphs_refused():
    for text in ("alpha\u200e", "alpha\u200f", "alpha\ufff9",
                 "alpha\ufffa", "alpha\ufffb"):
        assert dv.exam_text_or_none(text) is None, repr(text)
    assert dv.exam_text_or_none("café 资料") == "café 资料"
    rep = _run([_item(q="alpha\u200e?")])
    assert rep["total"] == 0 and rep["passed"] is False
