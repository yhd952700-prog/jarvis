"""b22: quantified alternation overlap is catastrophic too.

_catastrophic_pattern only saw inner unbounded quantifiers, so
(a|aa)+ / (a|a?)+ / ([a-c]|b)+ passed pattern_or_none and hung the
validator exponentially on a near-miss string.  Disjoint branches
(cat|dog)+ and non-prefix literals (bar|baz)+ keep.
"""
from src.common.schema_value import json_schema_or_none, pattern_or_none

EVIL = [
    r"(a|aa)+$", r"(a|a?)+$", r"(a|aa)*$", r"((a|aa))+$",
    r"(?:a|aa)+$", r"(a|aa){30}$", r"(a|aa){2,}$", r"(ab|a)+$",
    r"([a-c]|b)+$", r"(\w|_)+$", r"(a|b?)+$", r"(a|)+$",
    r"(a+)+$", r"(\w+\s?)*$",
]
BENIGN = [
    r"^(cat|dog)+$", r"^(foo|bar|baz)+$", r"^(bar|baz)+$",
    r"^(ab|cd|ef)*$", r"^[a-z]+$", r"^\d{4}-\d{2}-\d{2}$",
    r"^(?:https?://)?[a-z]+$", r"(a|aa)?$", r"(a?)+$",
]


def test_quantified_alternation_overlap_rejected():
    for pat in EVIL:
        assert pattern_or_none(pat) is None, pat
        assert json_schema_or_none({"pattern": pat}) is None, pat


def test_disjoint_alternation_keeps():
    for pat in BENIGN:
        assert pattern_or_none(pat) is not None, pat
