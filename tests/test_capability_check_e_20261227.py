import sys, unicodedata
sys.path.insert(0, ".")
import pytest
from src.common import capability_value as cv
from src.kernels.capability import CapabilityEntry, CapabilityScope

SPLIT = "sk- " + "a" * 40

def mk(**kw):
    d = dict(id="cap1", version="1.0.0", namespace="core", name="Cap",
             description="d", scope=CapabilityScope.L3, owner="own")
    d.update(kw); return CapabilityEntry(**d)

def test_shadow_identity_canonical():
    assert cv.token_or_none(unicodedata.normalize("NFD", "café")) == "café"
    assert cv.token_or_none("ｃａｐ1") == "cap1"
    assert cv.single_line_or_none("a\u00a0b") == "a b"
    assert cv.single_line_or_none("a  b") == "a b"
    assert cv.actions_or_none(["read", "ｒｅａｄ",
                               unicodedata.normalize("NFD", "café"),
                               "café"]) == frozenset({"read", "café"})
    e = mk(id="ｃａｐ1", namespace="ｃｏｒｅ", tags={"ｒｅａｄ"})
    assert (e.id, e.namespace, e.tags) == ("cap1", "core", {"read"})

def test_reserved_and_no_substance_refused():
    for bad in ("role:admin", "ｒｏｌｅ：admin", "principal:alice",
                "human:alice", "global_legacy", "__unassigned__",
                "!!!", "\u0301\u0301"):
        assert cv.token_or_none(bad) is None, bad
    assert cv.single_line_or_none("!!!") is None
    assert cv.single_line_or_none("*") == "*"
    assert cv.token_or_none("*") == "*"
    with pytest.raises(ValueError):
        mk(owner="role:admin")
    with pytest.raises(ValueError):
        mk(id="!!!")

def test_noncharacters_refused():
    for bad in ("a\ufdd0b", "a\ufffeb", "a\U0001fffe b"):
        assert cv.token_or_none(bad) is None
        assert cv.single_line_or_none(bad) is None
        assert cv.audit_text_or_none(bad) is None
        assert cv.text_or_none(bad) is None
        assert cv.metadata_or_none({"note": bad}) is None
    assert cv.audit_text_or_none("café ★ ok") == "café ★ ok"

def test_metadata_split_secret_and_negative_zero():
    assert cv.metadata_or_none({"note": SPLIT}) is None
    assert cv.metadata_or_none({SPLIT: "x"}) == {}  # secret keys drop
    out = cv.metadata_or_none({"n": -0.0, "note": "plain"})
    assert out == {"n": 0.0, "note": "plain"}
    assert str(out["n"]) == "0.0"

def test_epoch_negative_zero_canonical():
    assert str(cv.finite_epoch_or_none(-0.0)) == "0.0"
    assert cv.finite_epoch_or_none(1700000000) == 1700000000.0

def test_padding_not_false_kill():
    assert cv.single_line_or_none(" " * 1000 + "doc1") == "doc1"
    assert cv.token_or_none(" " * 1000 + "cap1") == "cap1"
