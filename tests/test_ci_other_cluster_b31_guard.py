"""other cluster b31: gitignore ** matching must not hang.

_match_double_star translated caller patterns to a regex ("**"
segment -> ".*", segment "*" -> "[^/]*") and ran re.match: twelve
"**" segments against a 30-segment path (or "*a" repeats in a
segment next to a "**") backtracked exponentially and hung
is_ignored.  Matching is now a token DP with the same semantics,
and pattern/filepath/text are capped fail-closed.
"""
from plugins.gitignore.gitignore_plugin import GitignorePlugin


def _plugin():
    p = GitignorePlugin()
    p.initialize()
    p.activate()
    return p


def test_double_star_evil_patterns_do_not_hang():
    p = _plugin()
    assert p.is_ignored("/".join(["a"] * 30),
                        "/".join(["**"] * 12 + ["b"])) is False
    assert p.is_ignored("a/" + "a" * 35,
                        "a/**/" + "*a" * 12 + "b") is False
    assert p.is_ignored("/".join(["a"] * 30),
                        "/".join(["**"] * 12 + ["a"])) is True


def test_double_star_semantics_preserved():
    p = _plugin()
    assert p.is_ignored("src/x/main.py", "src/**/*.py") is True
    assert p.is_ignored("a/x/b", "a/**/b") is True
    # Old regex semantics: "**" still needs its slashes.
    assert p.is_ignored("a/b", "a/**/b") is False
    # Non-** face is fnmatch: "*" crosses "/" there (old semantics).
    assert p.is_ignored("a/b/c.py", "a/*.py") is True
    assert p.is_ignored("a/c.py", "a/*.py") is True
    # Non-** faces keep fnmatch character classes.
    assert p.is_ignored("b", "[ab]") is True
    assert p.is_ignored("build/out.o", "build/") is False
    assert p.is_ignored("build", "build/", is_dir=True) is True
    assert p.is_ignored("keep.log", "*.log\n!keep.log") is False


def test_caps_fail_closed():
    p = _plugin()
    assert p.is_ignored("a" * 5000, "*") is False
    assert p.is_ignored("a.py", "x" * 2001) is False
    assert p.is_ignored("a.py", "*" * 1_000_001) is False
    assert p.is_ignored(None, "*") is False
    assert p.is_ignored("a.py", None) is False
    assert p.is_ignored("a.py", "*.py") is True
