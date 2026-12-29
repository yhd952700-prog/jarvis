"""exam-check-h: residual exam shapes (20261228).

Chinese-bracket wrapped and fullwidth-separator source ids
posed beside the bare identity secret/org faces already
refuse; dot/slash/hyphen ``my pin is`` labelled text rode
question and keyword beside the spaced spelling already
refused; colon/comma/semicolon/pipe/CJK-punctuation separator
and Chinese-bracket wrapped respellings inflated total and
keywords never matched the canonical answer; Chinese-bracket
wrapped category / Chinese label read unknown beside the
canonical category.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.common import distill_value as dv

GOOD = lambda q: "alpha beta well known"  # noqa: E731


def _run(items):
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=GOOD, teacher_fn=GOOD,
        student_cost_per_item=0.1, teacher_cost_per_item=1.0)


def _item(q="alpha?", src="s1", kw=("alpha",), cat="summary"):
    return {"question": q, "expected_keywords": list(kw),
            "source_example_id": src, "category": cat}


def test_wrapped_fullwidth_source_refused():
    for src in ("【ex-1】", "《ex-1》", "「ex-1」", "『ex-1』",
                "〈ex-1〉", "〔ex-1〕", "【account:alice】",
                "alice－bob", "alice＿bob", "alice．bob",
                "alice：bob", "alice／bob", "alice＼bob"):
        assert dv.exam_text_or_none(src, 128, identity=True) is None, src
    rep = _run([_item(src="alice"),
                _item(q="beta?", src="【alice】", kw=("beta",))])
    assert rep["total"] == 1
    for src in ("s1", "alice.bob", "alice/bob", "mary-ann",
                "café", "read:docs", "llama3:8b", "AT&T"):
        assert dv.exam_text_or_none(src, 128, identity=True) == src, src


def test_separator_pin_is_labelled_refused():
    for q in ("my.pin.is.1234 alpha?", "my/pin/is/1234 alpha?",
              "my-pin-is-1234 alpha?"):
        assert dv.exam_text_or_none(q) is None, q
        assert dv.keywords_or_none([q.split()[0]]) is None, q
    assert _run([_item(q="my.pin.is.1234 alpha?")])["total"] == 0
    for q in ("pin count is 3?", "password manager notes?",
              "bank account explained?"):
        assert dv.exam_text_or_none(q) is not None, q


def test_separator_bracket_respelling_one_item():
    for q2 in ("alpha:beta?", "alpha;beta?", "alpha,beta?",
               "alpha|beta?", "alpha，beta?", "alpha、beta?",
               "alpha：beta?"):
        rep = _run([_item(q="alpha beta?", kw=("alpha beta",)),
                    _item(q=q2, src="s2", kw=("alpha beta",))])
        assert rep["total"] == 1, q2
    for q2 in ("【alpha?】", "《alpha?》", "「alpha?」"):
        rep = _run([_item(), _item(q=q2, src="s2")])
        assert rep["total"] == 1, q2
    assert _answer_passes("alpha, beta", ["alpha beta"]) is True
    assert _answer_passes("alpha: beta", ["alpha beta"]) is True
    assert _answer_passes("well:known", ["well known"]) is True
    # Equation / time / number / language spellings keep.
    assert dv.exam_fold("a+b") == "a+b"
    assert dv.exam_fold("a=20b") == "a=20b"
    assert dv.exam_fold("12:30") == "12:30"
    assert dv.exam_fold("1,000") == "1,000"
    assert _answer_passes("C++", ["C++"]) is True


def test_wrapped_category_and_label_read_true():
    for cat in ("《summary》", "〈summary〉", "summary，",
                "summary、", "《资料摘要》", "「资料摘要」",
                "【资料摘要】", "资料摘要。", "资料摘要："):
        assert dv.category_or_none(cat, dv.CATEGORY_LABELS) == "summary", cat
    assert dv.level_or_none("《sensitive》") == "sensitive"
    assert dv.level_or_none("《敏感》") == "sensitive"
    assert dv.category_or_none("nonsense", dv.CATEGORY_LABELS) is None
    assert dv.level_or_none("non-sensitive") is None
