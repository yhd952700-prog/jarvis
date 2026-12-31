"""other cluster b29: regex plugin replacement amplification gated.

b25 capped pattern/text and gated catastrophic patterns, but
replace() left replacement unbounded: pattern "a" on 100k text
with a 100k replacement materialised a 10GB result
(MemoryError). replace_with_groups had no cumulative bound and
explain() was the one op with no pattern cap.
"""
from plugins.regex.regex_plugin import RegexPlugin


def _plugin():
    p = RegexPlugin()
    p.initialize()
    p.activate()
    return p


def test_replace_amplification_rejected():
    p = _plugin()
    # plain replacement amplification
    assert p.replace("a", "a" * 100_000, "x" * 100_000).success is False
    # backref amplification: \1 repeated over a long group
    assert p.replace(r"(a+)", "a" * 50_000, r"\1" * 500).success is False
    # replacement itself over cap / non-str / bad count
    assert p.replace("a", "aaa", "x" * 100_001).success is False
    assert p.replace("a", "aaa", 123).success is False
    assert p.replace("a", "aaa", "b", count=-1).success is False
    assert p.replace("a", "aaa", "b", count=True).success is False


def test_replace_with_groups_bounded():
    p = _plugin()
    big = p.replace_with_groups("a", "a" * 1000, lambda m: "x" * 100_000)
    assert big.success is False
    non_str = p.replace_with_groups("a", "aaa", lambda m: 123)
    assert non_str.success is False


def test_explain_capped_and_benign_unchanged():
    p = _plugin()
    assert p.explain("a" * 2001)["error"] == "pattern too large"
    assert p.explain(123)["error"] == "pattern too large"
    ok = p.explain(r"\d+")
    assert ok["group_count"] == 0 and ok["components"]
    # benign replace paths unchanged, incl. backrefs and count
    assert p.replace(r"\d", "a1b2", "#").result == "a#b#"
    assert p.replace(r"(\w+)@(\w+)", "u@h", r"\2@\1").result == "h@u"
    assert p.replace("a", "aaa", "b", count=2).result == "bba"
    assert p.replace("a", "aaa", "b", count=2).replacements_made == 2
    grouped = p.replace_with_groups(r"\d", "a1b2", lambda m: "#")
    assert grouped.success is True and grouped.result == "a#b#"
