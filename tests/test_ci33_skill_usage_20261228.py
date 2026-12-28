"""ci33-skill regressions (CI 52284611910 skill_draft + usage).

Root causes, all in shape judgement disagreeing with the real
producer/consumer shape:

* ``failure_params_or_none`` judged every params string as a
  single-line label, so any multiline document (skill text,
  html, ticket body) read as unsafe and the param was deleted
  before the TS core saw it ("skill document is empty" /
  "text must be a string"); strings over the 8k/20k log caps
  were dropped/truncated the same way.
* ``usage_summary_view_or_none`` only accepted the grouping
  face's ``unknown_price`` spelling, while account_usage /
  economy-billing rows say ``unknown`` -- every summary with
  an unpriced model 502'd.
* ``_scope_owners`` label-judged owners before principal
  normalization, so ``" human:alice "`` dropped out of the
  owner set and the summary matched nothing.
"""
from src.common.failure_value import failure_params_or_none
from src.common.usage_value import usage_summary_view_or_none
from src.gateway.account_usage import _scope_owners

SKILL = ("---\nname: demo-skill\ndescription: does a thing\n"
         "---\nStep one.\nStep two.\n")


def test_params_multiline_document_survives():
    cleaned = failure_params_or_none({"text": SKILL, "n": 1})
    assert cleaned == {"text": SKILL, "n": 1}


def test_params_large_document_not_truncated():
    doc = SKILL + ("body line\n" * 6000)  # > 20k log cap
    cleaned = failure_params_or_none({"text": doc})
    assert cleaned["text"] == doc


def test_params_secret_and_invisible_still_drop():
    secret = "sk-" + "a" * 32
    cleaned = failure_params_or_none(
        {"note": secret, "bad": "hel\u3164lo", "ok": "fine\nline"})
    assert cleaned == {"ok": "fine\nline"}


def _summary(status):
    return {
        "calls": 1, "tokens_in": 10, "tokens_out": 5,
        "cost": 0.0, "cost_complete": False,
        "unknown_models": ["unpriced-model"],
        "by_model": [{
            "model": "unpriced-model", "tokens_in": 10,
            "tokens_out": 5, "tokens_cache_read": 0,
            "tokens_cache_write": 0, "total_tokens": 15,
            "cost": None, "pricing_status": status,
            "message": "",
        }],
    }


def test_summary_unknown_pricing_spellings():
    for status in ("unknown", "unknown_price"):
        view = usage_summary_view_or_none(_summary(status))
        assert view is not None, status
        assert view["by_model"][0]["pricing_status"] == status
    assert usage_summary_view_or_none(_summary("free")) is None


def test_scope_owners_normalizes_before_judging():
    assert _scope_owners([" human:alice "]) == ("alice",)
    assert _scope_owners("human:alice") == ("alice",)
    assert _scope_owners(["role:admin"]) == ()
    assert _scope_owners(None) is None
    assert _scope_owners([{"x": 1}]) == ()
