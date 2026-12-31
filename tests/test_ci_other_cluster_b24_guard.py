"""b24: escape spellings / verbose mode / optional runs hid ReDoS.

b22/b23 judged branch first atoms by their spelling, so an
escape-encoded literal passed as disjoint from the char it
matches: ``(\\x61|aa)+``, ``(\\u0061|aa)+``, ``(\\141|aa)+``,
``(\\N{LATIN SMALL LETTER A}|aa)+`` and ``([\\x61]|a)+`` all
hung exponentially.  Verbose mode hid the same overlap behind
ignored whitespace (``(?x)(a |aa)+``), and 22+ adjacent
optional atoms (``a?a?a?...b``, ``a{0,1}``/``[a]?``/``(a?)``
spellings) partitioned exponentially with no quantifier the
nested scan could see.  Disjoint escape branches, verbose
disjoint branches and short optional runs keep.
"""
from src.common.schema_value import json_schema_or_none, pattern_or_none

EVIL = [
    r"(\x61|aa)+$", r"(\u0061|aa)+$", r"(\U00000061|aa)+$",
    r"(\141|aa)+$", r"(\N{LATIN SMALL LETTER A}|aa)+$",
    r"([\x61]|a)+$", r"([\141]|a)+$", r"([\x61-\x63]|b)+$",
    r"(?x)(a |aa)+$", r"(?x:a |aa)+$", "(?x)(a #note\n|aa)+$",
    r"(?x)a * a * a * a * a * b",
    "a?" * 30 + "b", "a{0,1}" * 30 + "b", "[a]?" * 30 + "b",
    "(a?)" * 30 + "b", r"a*\x61*a*\x61*a*b",
    r"(\x61|aa)*$", r"(a|aa)+$", r"(a+)+$",
]
BENIGN = [
    r"^(\x62|aa)+$", r"^([\x62]|a)+$", r"^(\n|aa)+$",
    r"(?x)^(bar | baz)+$", r"(?x)^ \d{4} - \d{2} - \d{2} $",
    "a?" * 10 + "b", r"^(cat|dog)+$", r"^[a-z]+$",
    r"^\d{4}-\d{2}-\d{2}$", r"(a?)+$", r"^(?:https?://)?[a-z]+$",
    r"^[\w.-]+@[\w.-]+\.\w+$", r"^([a\-z]|b)+$",
]


def test_escape_verbose_optional_catastrophic_rejected():
    for pat in EVIL:
        assert pattern_or_none(pat) is None, pat
        assert json_schema_or_none({"pattern": pat}) is None, pat


def test_disjoint_escape_and_short_optional_keeps():
    for pat in BENIGN:
        assert pattern_or_none(pat) is not None, pat
