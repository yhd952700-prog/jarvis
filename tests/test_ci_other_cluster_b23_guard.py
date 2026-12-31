"""b23: group prefixes / bounded ranges hid catastrophic patterns.

b22 stripped only ``(?:`` so named ``(?P<n>a|aa)+`` and flag
``(?i:a|aa)+`` groups passed, ``(?i)(a|A)+`` branches overlapped
only after case folding, bounded inner ranges ``(a{1,3})+`` and
bounded outer repeats ``(a+){10}`` partitioned exponentially though
no quantifier was unbounded, and five adjacent overlapping
variable atoms ``a*a*a*a*a*b`` hung with no group at all.
Disjoint branches, exact ``{3}`` inner and ``{2}`` outer keep.
"""
from src.common.schema_value import json_schema_or_none, pattern_or_none

EVIL = [
    r"(?P<n>a|aa)+$", r"(?i:a|aa)+$", r"(?s:a|aa)+$",
    r"((?P<n>a|aa))+$", r"(?i)(a|A)+$", r"(?i:a|A)+$",
    r"(?i)([A-Z]|[a-z])+$", r"(a{1,3})+$", r"(a{2,5})+$",
    r"(a{0,3})*$", r"(a{,5})+$", r"(a+){10}$", r"(a+){3}$",
    r"(a*){5}$", r"a*a*a*a*a*b", r".*.*.*.*.*x",
    r"(a+)(a+)(a+)(a+)(a+)(a+)$", r"(a|aa)+$", r"(a+)+$",
]
BENIGN = [
    r"^(cat|dog)+$", r"^(foo|bar|baz)+$", r"^(ab|cd|ef)*$",
    r"^[a-z]+$", r"^\d{4}-\d{2}-\d{2}$", r"(a|aa)?$", r"(a?)+$",
    r"(a|A)+$", r"([A-Z]|[a-z])+$", r"(?P<n>cat|dog)+$",
    r"(?i:cat|dog)+$", r"(a+){2}$", r"(a{3})+$", r"a*a*a*b",
    r"^[\w.-]+@[\w.-]+\.\w+$",
]


def test_prefixed_and_bounded_catastrophic_rejected():
    for pat in EVIL:
        assert pattern_or_none(pat) is None, pat
        assert json_schema_or_none({"pattern": pat}) is None, pat


def test_disjoint_and_exact_keeps():
    for pat in BENIGN:
        assert pattern_or_none(pat) is not None, pat
