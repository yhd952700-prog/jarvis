"""memory-check-g 20261228: shadow/invisible/consistency residual.

f stopped twice before any code; a-e judged surfaces not redone.
Probe first (temp only): fullwidth/human:/namespace/ADS/encoded/
Windows/traversal identities were second memory buckets beside the
bare name; PUA/unassigned/leading-mark text rode; split secret rode
body text; fullwidth/homoglyph sensitive keys rode context; case/
fullwidth shadow duplicates rode str_list and context; -0.0 rode
timestamp/embedding/context floats.
"""
import math

from src.common import memory_value as m

SPLIT = "split s.k-abcdefghijklmnopqrstuvwx"


def test_identity_second_spellings_fold_or_refuse():
    assert m.judged_identity("alice") == "alice"
    assert m.judged_identity("ＡＬＩＣＥ") == "alice"
    assert m.judged_identity("human:alice") == "alice"
    assert m.judged_identity("cafe\u0301") == "café"
    for bad in ("agent:alice", "alice:ads", "alice::$DATA",
                "%61lice", "CON", "con.txt", "../alice",
                "alice/bob", ".alice", "alice.", "alice..bob",
                "global_legacy", "alice\ue000", "\u0301alice"):
        assert m.judged_identity(bad) is None, bad
        assert m.judged_id(bad) is None, bad
    assert m.judged_identity("llama3:8b") == "llama3:8b"
    assert m.judged_identity("中文员工") == "中文员工"
    assert m.judged_id(" ep-1 ") == "ep-1"


def test_shadow_glyph_and_leading_mark_text_refused():
    assert m.judged_text_or_none("hello\ue000world") is None
    assert m.judged_text_or_none("hello\u0378") is None
    assert m.judged_text_or_none("\u0301hello") is None
    assert m.judged_text_or_none("café") == "café"
    assert m.clean_context({"k": "v\ue000"}) == {}
    assert m.clean_context({"k\ue000": 1}) == {}


def test_split_secret_body_text_refused():
    assert m.judged_text_or_none(SPLIT) is None
    assert m.clean_context({"note": SPLIT, "ok": 1}) == {"ok": 1}
    assert m.judged_str_list([SPLIT, "ok"]) == ["ok"]


def test_shadow_sensitive_keys_dropped():
    cleaned = m.clean_context({
        "ｔoken": "x", "t\u043eken": "y",
        "nested": {"ＡpiKey": "z", "keep": 1},
        "author": "alice",
    })
    assert cleaned == {"nested": {"keep": 1}, "author": "alice"}


def test_shadow_duplicates_first_wins():
    assert m.judged_str_list(
        ["GPU", "gpu", "ＧＰＵ", "café", "cafe\u0301"]) == \
        ["GPU", "café"]
    assert m.clean_context({"Key": 1, "key": 2, "ｋey": 3}) == \
        {"Key": 1}
    assert m.judged_metadata({"Name": "a", "name": "b"}) == \
        {"Name": "a"}


def test_negative_zero_normalised():
    assert math.copysign(1.0, m.judged_timestamp(-0.0)) == 1.0
    emb = m.judged_embedding([-0.0, 1])
    assert emb == [0.0, 1.0]
    assert math.copysign(1.0, emb[0]) == 1.0
    cleaned = m.clean_context({"a": -0.0, "b": [-0.0]})
    assert math.copysign(1.0, cleaned["a"]) == 1.0
    assert math.copysign(1.0, cleaned["b"][0]) == 1.0
