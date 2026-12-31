"""exam-check-g: residual exam shapes (20261228).

Synonym / non-ASCII namespace and leet-reserved source ids
posed beside the bare identity grant/gdpr/device faces already
refuse; labelled PII / bank-pin text rode question and keyword
mascot/profile faces already refuse; a bare email was refused
beside the principal keep ruling; separator/camel/quote/
apostrophe respellings inflated total and keywords never
matched the canonical answer.
"""
from src.ai.distill import DistillEvaluator, _answer_passes
from src.common import distill_value as dv

GOOD = lambda q: "alpha beta well known email draft don't"  # noqa: E731


def _run(items, **kw):
    kw.setdefault("student_cost_per_item", 0.1)
    kw.setdefault("teacher_cost_per_item", 1.0)
    return DistillEvaluator().evaluate(
        exam_items=items, student_fn=GOOD, teacher_fn=GOOD, **kw)


def _item(q="alpha?", src="s1", kw=("alpha",), cat="summary"):
    return {"question": q, "expected_keywords": list(kw),
            "source_example_id": src, "category": cat}


def test_namespace_and_leet_reserved_source_refused():
    for src in ("account:ex-1", "person:ex-1", "identity:ex-1",
                "contact:ex-1", "operator:ex-1", "sender:ex-1",
                "author:ex-1", "creator:ex-1", "approver:ex-1",
                "reviewer:ex-1", "manager:ex-1", "leader:ex-1",
                "staff:ex-1", "worker:ex-1", "user:ex-1",
                "admin:ex-1", "device:ex-1", "team:ex-1",
                "4ccount:ex-1", "[account]:ex-1",
                "human密ex-1", "role\U0001f600ex-1",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy"):
        assert dv.exam_text_or_none(src, 128, identity=True) is None, src
    rep = _run([_item(src="ex-1"),
                _item(q="beta?", src="account:ex-1", kw=("beta",))])
    assert rep["total"] == 1
    for src in ("s1", "alice.bob", "mary-ann", "café",
                "llama3:8b", "alice/bob", "AT&T", "a=b",
                "read:docs", "token_count"):
        assert dv.exam_text_or_none(src, 128, identity=True) == src, src


def test_labelled_pii_bank_pin_refused():
    for q in ("身份证号-110101199001011234 alpha?",
              "magic_link-abcdef123456 alpha?",
              "pin code 1234 alpha?", "my pin is 1234 alpha?",
              "信用分 750 alpha?", "invite_code-abcdef alpha?",
              "ssh_key-abcdef alpha?"):
        assert dv.exam_text_or_none(q) is None, q
    for kw in ("身份证号-110101199001011234",
               "magic_link-abcdef123456", "bank_account-123456789",
               "pin code 1234", "credit-score-750", "passw0rd"):
        assert dv.keywords_or_none([kw]) is None, kw
    assert _run([_item(q="magic_link-abcdef123456 alpha?")])["total"] == 0
    # Bare topic / prose keeps.
    for q in ("password manager notes?", "token count 5?",
              "bank account explained?", "magic_link?",
              "credit score explained?", "pin count is 3?"):
        assert dv.exam_text_or_none(q) is not None, q


def test_bare_email_keeps_labelled_refused():
    assert dv.exam_text_or_none(
        "alice@example.com", 128, identity=True) == "alice@example.com"
    assert dv.keywords_or_none(["alice@example.com"]) == [
        "alice@example.com"]
    assert _answer_passes("alice@example.com",
                          ["alice@example.com"]) is True
    assert dv.exam_text_or_none("email: alice@example.com") is None


def test_separator_camel_quote_respelling_one_item():
    for q2 in ("well_known?", "well known?"):
        rep = _run([_item(q="well-known?", kw=("well-known",)),
                    _item(q=q2, src="s2", kw=("well-known",))])
        assert rep["total"] == 1, q2
    rep = _run([_item(q="email draft?", kw=("email draft",)),
                _item(q="emailDraft?", src="s2", kw=("email draft",))])
    assert rep["total"] == 1
    for q2 in ('"alpha?"', "'alpha?'"):
        rep = _run([_item(), _item(q=q2, src="s2")])
        assert rep["total"] == 1, q2
    rep = _run([_item(q="don't?", kw=("don't",)),
                _item(q="don’t?", src="s2", kw=("don't",))])
    assert rep["total"] == 1
    rep = _run([_item(q="alpha.beta?"),
                _item(q="alpha․beta?", src="s2")])
    assert rep["total"] == 1
    assert _answer_passes("well known", ["well-known"]) is True
    assert _answer_passes("well-known", ["well_known"]) is True
    assert _answer_passes("email draft", ["emailDraft"]) is True
    assert _answer_passes("alpha", ["'alpha'"]) is True
    assert _answer_passes("don't", ["don’t"]) is True
    # Equation / number / model spellings keep.
    assert dv.exam_fold("a=20b") == "a=20b"
    assert dv.exam_fold("100% coverage") == "100% coverage"
    assert dv.exam_fold("version 101") == "version 101"
