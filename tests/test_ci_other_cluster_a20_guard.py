"""ci-other-cluster-a20: scalar judgement copies to sole authorities.

_judged_cap copied in audio/budget/capability beside the policy
authority; exact-text copied in chain/knowledge/pkce; cookie/upload
_text used isinstance so an evil str subclass len hook crashed the
gate; crm/salesforce retry_after float(Fraction(10**400)) raised
OverflowError uncaught; confluence/zendesk string-list, causal/
sandbox finite-nonneg and interval/poll finite-number each copied.
"""
import ast
import os
from fractions import Fraction

COMMON = os.path.join(os.path.dirname(__file__), "..", "src", "common")

FACES = [
    ("audio_value.py", "_judged_cap"), ("budget_value.py", "_judged_cap"),
    ("capability_value.py", "_judged_cap"),
    ("chain_value.py", "_exact_text"), ("knowledge_value.py", "_exact_text"),
    ("pkce_value.py", "_plain"),
    ("salesforce_value.py", "sf_retry_after"),
    ("cookie_value.py", "_text"), ("upload_value.py", "_text"),
    ("confluence_value.py", "confluence_string_list_value"),
    ("zendesk_value.py", "zendesk_string_list_value"),
    ("causal_value.py", "_finite_nonneg"),
    ("sandbox_value.py", "finite_nonneg_number_or_none"),
    ("interval_value.py", "_number"), ("poll_value.py", "_number"),
]


def test_no_copy_defs_remain():
    for fn, name in FACES:
        tree = ast.parse(open(os.path.join(COMMON, fn)).read())
        defs = [n.name for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == name]
        assert not defs, (fn, name)


def test_identity_and_behaviour():
    from src.common.policy_value import (
        bounded_plain_text_or_none, exact_text_within_cap,
        finite_nonnegative_or_none, finite_number_or_none,
        judged_cap_or_none)
    from src.common.crm_value import crm_retry_after, string_list_value
    from src.common.audio_value import _judged_cap
    from src.common.chain_value import _exact_text
    from src.common.pkce_value import _plain
    from src.common.salesforce_value import sf_retry_after
    from src.common.cookie_value import _text as cookie_text
    from src.common.upload_value import _text as upload_text
    from src.common.confluence_value import confluence_string_list_value
    from src.common.zendesk_value import zendesk_string_list_value
    from src.common.causal_value import _finite_nonneg
    from src.common.interval_value import _number
    assert _judged_cap is judged_cap_or_none
    assert _exact_text is exact_text_within_cap
    assert _plain is exact_text_within_cap
    assert sf_retry_after is crm_retry_after
    assert cookie_text is bounded_plain_text_or_none
    assert upload_text is bounded_plain_text_or_none
    assert confluence_string_list_value is string_list_value
    assert zendesk_string_list_value is string_list_value
    assert _finite_nonneg is finite_nonnegative_or_none
    assert _number is finite_number_or_none
    # crash faces closed, benign kept
    assert crm_retry_after(Fraction(10 ** 400, 1)) == 10.0
    assert crm_retry_after("2.5") == 2.5
    assert crm_retry_after(-5) == 0.0
    assert crm_retry_after(99999) == 3600.0

    class Evil(str):
        def __len__(self):
            raise RuntimeError("hook")

    assert cookie_text(Evil("ab"), 10) is None
    assert cookie_text("ab", 10) == "ab"
    assert cookie_text("", 10) is None
    assert cookie_text("", 10, allow_empty=True) == ""
    assert cookie_text("a\x01b", 10) is None
    assert judged_cap_or_none(5, 10) == 5
    assert judged_cap_or_none(0, 10) is None
    assert judged_cap_or_none(True, 10) is None
    assert exact_text_within_cap("abc", 3) == "abc"
    assert exact_text_within_cap("abcd", 3) is None
    assert string_list_value(" x ") == ["x"]
    assert string_list_value(["a", "", 1, " b "]) == ["a", "b"]
    assert string_list_value(5) == []
    assert finite_nonnegative_or_none(10 ** 400) is None
    assert finite_nonnegative_or_none(-1) is None
    assert finite_nonnegative_or_none(2) == 2.0
    assert finite_number_or_none(10 ** 400) is None
