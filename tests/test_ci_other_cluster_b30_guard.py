"""other cluster b30: regex plugin output amplification + crash faces.

b29 bounded replace() output, but find_all/extract_groups/split
still materialised every match with all its groups: "()"*500 on
20k text built 10M group slots, nested groups copy the same chars
per group. Deep nesting inside the pattern cap crashed
re.compile with RecursionError, bad flags with ValueError, and
garbage max_matches/maxsplit/cache_size/name/replacement_func
crashed with TypeError/AttributeError -- none caught by the ops'
re.error handlers.
"""
from plugins.regex.regex_plugin import RegexPlugin


def _plugin():
    p = RegexPlugin()
    p.initialize()
    p.activate()
    return p


def test_output_amplification_rejected():
    p = _plugin()
    # group-slot amplification
    assert p.find_all("()" * 500, "a" * 20_000).success is False
    assert p.extract_groups("()" * 500, "a" * 20_000) == []
    assert p.split("()" * 500, "a" * 20_000) == ["a" * 20_000]
    # copied-char amplification via nested groups
    nested = "(" * 100 + ".{1000}" + ")" * 100
    assert p.find_all(nested, "a" * 200_000).success is False
    assert p.split(nested, "a" * 200_000) == ["a" * 200_000]
    # plain match-count amplification
    assert p.find_all("a", "a" * 200_000).success is False
    assert p.extract_groups("a", "a" * 200_000) == []


def test_crash_faces_fail_closed():
    p = _plugin()
    deep = "(" * 500 + "a" + ")" * 500
    assert p.validate(deep).is_valid is False
    assert p.match(deep, "a") is False
    assert p.match("a", "a", flags="x") is False
    assert p.match("a", "a", flags=999999) is False
    assert p.match("a", "a", flags=True) is False
    assert p.find_all("a", "aaa", max_matches="x").success is False
    assert p.find_all("a", "aaa", max_matches=-1).success is False
    assert p.split("a", "aaa", maxsplit="x") == ["aaa"]
    assert p.split("a", "aaa", maxsplit=-1) == ["aaa"]
    assert p.get_pattern_by_name(123) is None
    assert p.replace_with_groups("a", "aaa", 123).success is False
    assert RegexPlugin().initialize({"cache_size": "x"}) is False
    assert RegexPlugin().initialize({"cache_size": 10 ** 9}) is False
    assert RegexPlugin().initialize({"cache_size": 0}) is False


def test_benign_unchanged():
    p = _plugin()
    r = p.find_all(r"(\d+)", "a1 b22 c333")
    assert r.success is True and r.match_count == 3
    assert [m.text for m in r.matches] == ["1", "22", "333"]
    # explicit in-cap max_matches still truncates with success
    t = p.find_all("a", "a" * 1000, max_matches=10)
    assert t.success is True and t.match_count == 10
    assert p.find_all("a", "aaa", max_matches=0).match_count == 0
    assert p.split(r"\s+", "a b  c") == ["a", "b", "c"]
    assert p.split(r"(\d+)", "a1b22c") == ["a", "1", "b", "22", "c"]
    assert p.split("a", "aaa", maxsplit=1) == ["", "aa"]
    g = p.extract_groups(r"(?P<word>\w+)@(?P<host>\w+)", "u@h x@y")
    assert [d["named_groups"] for d in g] == [
        {"word": "u", "host": "h"}, {"word": "x", "host": "y"}]
    assert p.get_pattern_by_name("EMAIL").name == "email"
    assert p.match("a", "A", flags=2) is True  # re.IGNORECASE
    assert RegexPlugin().initialize({"cache_size": 10}) is True
