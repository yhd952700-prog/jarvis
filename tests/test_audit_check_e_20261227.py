"""audit-check-e 20261227: shadow/invisible/consistency residuals."""
from src.common import audit_value as av

SECRET = "sk-" + "a" * 24


class EvilStr(str):
    def __eq__(self, other):
        raise RuntimeError("eq hook")
    __hash__ = str.__hash__


def test_token_shadow_identity():
    assert av.token_or_none("Ａｌｉｃｅ") == "Alice"
    assert av.token_or_none("аdmin") is None  # Cyrillic homoglyph
    assert av.token_or_none("alice\u2800") is None  # braille blank
    assert av.token_or_none("alice\u3164") is None  # Hangul filler
    assert av.token_or_none("alice\ufdd0") is None  # noncharacter
    assert av.token_or_none("!!!") is None  # no substance
    assert av.token_or_none("*") == "*"
    assert av.token_or_none("café") == "café"
    assert av.token_or_none(" " * 5000 + "alice") is None  # raw bound
    assert av.hash_chain_or_none(["abc", "ａｂｃ"]) is None


def test_text_message_invisible_and_split_secret():
    assert av.text_or_none("alice\u00a0smith") == "alice smith"
    assert av.text_or_none("hi\ufffe") is None
    assert av.message_or_none("hi\ufdd0") is None
    out = av.message_or_none("key sk- " + "a" * 24)
    assert out is not None and "a" * 24 not in out
    assert av.message_or_none("plain reason") == "plain reason"


def test_details_shadow_keys_and_numbers():
    assert av.details_copy_or_none(
        {"action": "a", "ａｃｔｉｏｎ": "b"}) is None
    assert av.details_copy_or_none({"ａｃｔｉｏｎ": "b"}) == {"action": "b"}
    assert av.details_copy_or_none({"a\ufdd0": 1}) is None
    out = av.details_copy_or_none({"a": -0.0})
    assert out == {"a": 0.0} and str(out["a"]) == "0.0"
    trail = av.trail_details_or_none(
        {"ａｃｔｉｏｎ": "forged", "ok": 1}, reserved=("action",))
    assert trail == {"ok": 1}


def test_export_projection_split_secret_and_neg_zero():
    for fn in (av.export_redact_or_none, av.projection_redact):
        out = fn({"note": "sk- " + "a" * 24})
        assert "a" * 24 not in str(out)
        out = fn({"note": "sk-|" + "a" * 24})
        assert "a" * 24 not in str(out)
        out = fn({"a": -0.0})
        assert str(out["a"]) == "0.0"


def test_numbers_evil_keys_and_shadow_fields():
    assert av.duration_ms_or_none(10 ** 400) == (False, None)
    ok, val = av.duration_ms_or_none(-0.0)
    assert ok and str(val) == "0.0"
    cov = av.judged_coverage({"coverage_ratio": -0.0})
    assert str(cov["coverage_ratio"]) == "0.0"
    assert av.judged_coverage({EvilStr("coverage_ratio"): 0.5}) is not None
    assert av.verdict_ok({
        EvilStr("totals"): {}, "counts": {"critical": 0, "warning": 0,
        "total": 0}, "chain": {}, "gaps": []}) is True
    assert av.separation_facts_or_none(
        {"ｄａｔａ＿ｅｑ＿ａｐｐ": True}) == {"data_eq_app": True}
    assert av.separation_facts_or_none(
        {"data_eq_app": True, "ｄａｔａ＿ｅｑ＿ａｐｐ": False}) is None
    assert av.event_kwargs_or_none(
        {"ｓｅｓｓｉｏｎ＿ｉｄ": "x"}, ("session_id",)) == {"session_id": "x"}
    assert av.event_kwargs_or_none(
        {"session_id": "x", "ｓｅｓｓｉｏｎ＿ｉｄ": "y"},
        ("session_id",)) is None
    assert av.stats_breakdown(
        {"login:ok": 1, "ｌｏｇｉｎ：ｏｋ": 2}) == {"login:ok": 3}
    assert str(av.judged_epoch(-0.0)) == "0.0"
    assert av.report_dir_or_none("/tmp/x\ufdd0") is None
    assert av.db_path_or_none("/tmp/x\ufffe.db") is None
