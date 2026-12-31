"""other cluster b25: regex plugin caller patterns gated.

The plugin compiled caller patterns with no catastrophic check,
no pattern/text cap: match(r"(a+)+$", "a"*28+"b") hung >5s.
_compile now gates through the schema authority judgement
(flags folded in), pattern/text are capped, validate shares
the gate.
"""
import re

from plugins.regex.regex_plugin import RegexPlugin


def _plugin():
    p = RegexPlugin()
    p.initialize()
    p.activate()
    return p


def test_catastrophic_patterns_rejected_every_op():
    p = _plugin()
    evil = r"(a+)+$"
    text = "a" * 28 + "b"
    assert p.match(evil, text) is False
    assert p.find_first(evil, text) is None
    assert p.find_all(evil, text).success is False
    assert p.replace(evil, text, "x").success is False
    assert p.replace_with_groups(evil, text, lambda m: "x").success is False
    assert p.split(evil, text) == [text]
    assert p.extract_groups(evil, text) == []
    assert p.validate(evil).is_valid is False


def test_flags_cannot_hide_hazard():
    p = _plugin()
    # IGNORECASE flag: (a|A)+ overlaps only once folded.
    assert p.match(r"(a|A)+$", "a" * 28 + "b", re.IGNORECASE) is False
    # VERBOSE flag: branch "a " is really "a".
    assert p.match(r"(a |aa)+$", "a" * 28 + "b", re.VERBOSE) is False


def test_caps_and_benign_unchanged():
    p = _plugin()
    assert p.match("a" * 2001, "a") is False
    assert p.match("a+", "a" * 1_000_001) is False
    assert p.find_all("a+", "a" * 1_000_001).success is False
    assert p.match(r"\d+", "123") is True
    assert p.find_all(r"\w+", "hi there").match_count == 2
    assert p.replace(r"\d", "a1b2", "#").result == "a#b#"
    assert p.split(",", "a,b") == ["a", "b"]
    assert p.validate(r"\d+").is_valid is True
    assert p.match(r"(bar|baz)+$", "barbaz") is True
