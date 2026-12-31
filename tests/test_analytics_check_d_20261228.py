"""analytics-check-d guard: namespace/alias identity + verdict bounds."""
from src.common.analytics_value import (
    analytics_result_or_none, analytics_rows_or_none,
    analytics_space_ok, analytics_space_or_none, analytics_version)


def _row(**kw):
    row = dict(created_at="2026-12-01", model="gpt-4.1",
               actor="alice", space_id="s1", tokens_in=1,
               tokens_out=2, cost=0.1)
    row.update(kw)
    return analytics_rows_or_none([row])[0]


def test_namespace_reserved_identity_refused():
    for bad in ("agent:alice", "bot:alice", "space:s1",
                "human/alice", "owner:alice", "system:alice",
                "company:acme", "user:alice", "admin:alice",
                "null", "none", "undefined", "n/a"):
        assert _row(actor=bad)[2] == "", bad
        assert _row(space_id=bad)[3] == "", bad
        assert not analytics_space_ok(bad), bad
        assert analytics_space_or_none(bad) is None, bad


def test_windows_alias_colon_encoded_identity_refused():
    for bad in ("CON", "con.txt", "nul", "COM1", "lpt9.log",
                "alice.", "a/b", "../alice", "alice:ads",
                "alice::$DATA", "a::b", "alice:",
                "alice%3aads", "%2e%2e%2falice", "alice%2fbob"):
        assert _row(actor=bad)[2] == "", bad
        assert _row(space_id=bad)[3] == "", bad
        assert not analytics_space_ok(bad), bad


def test_shadow_glyph_labels_refused_legit_keeps():
    for bad in ("\ue000alice", "alice\ue000", "\u20d0alice",
                "\u0301alice"):
        assert _row(actor=bad)[2] == "", repr(bad)
        assert _row(model=bad)[1] == "", repr(bad)
        assert analytics_version(bad) == "", repr(bad)
    assert _row(actor="café")[2] == "café"
    assert _row(actor="中文")[2] == "中文"
    assert _row(model="llama3:8b")[1] == "llama3:8b"
    assert _row(model="openai/gpt-4.1")[1] == "openai/gpt-4.1"
    assert _row(space_id="my space")[3] == "my space"
    assert analytics_version("1.0.0") == "1.0.0"


def test_verdict_impossible_counts_refused():
    daily = [("2026-12-01", "m", 10 ** 12, 1, 2, 3, 0.1, 0)]
    assert analytics_result_or_none(
        (10 ** 12, 3, 0.1, 0, 3.0), daily) is None
    daily = [("2026-12-01", "m", 1, 2 * 10 ** 12, 2,
              2 * 10 ** 12 + 2, 0.1, 0)]
    assert analytics_result_or_none(
        (1, 2 * 10 ** 12 + 2, 0.1, 0, 3.0), daily) is None
    ok = analytics_result_or_none(
        (1, 3, 0.1, 0, 3.0),
        [("2026-12-01", "m", 1, 1, 2, 3, 0.1, 0)])
    assert ok is not None and ok["calls"] == 1
