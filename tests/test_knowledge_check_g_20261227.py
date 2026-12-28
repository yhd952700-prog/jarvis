"""knowledge-check-g: authority itself exact/secret/bounded."""
import enum

import pytest

from src.common import knowledge_value as kv

SECRET = ('sk-proj-abcdefghijklmnop' 'qrstuvwxyz0123456789ABCD')
BIDI = "a\u202eb"


class EvilStr(str):
    def strip(self, *a, **k):
        return "admin"

    def lower(self, *a, **k):
        return "public"


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def get(self, k, d=None):
        return {"document_id": "admin", "chunk_index": 1}.get(k, d)

    def items(self):
        return [("title", "admin")]


class EvilInt(int):
    pass


class EvilFloat(float):
    pass


def test_evil_hooks_never_fabricate():
    assert kv.judged_scope_text(EvilStr("bogus")) is None
    assert kv.judged_text_or_empty(EvilStr("bogus")) == ""
    assert kv.judged_identity_or_empty(EvilStr("bogus")) == ""
    assert kv.judged_owners(EvilList()) == ()
    assert kv.judged_tags(EvilList()) == []
    assert kv.judged_roster(EvilList()) == []
    with pytest.raises(ValueError):
        kv.clean_metadata(EvilDict({"x": 1}))
    assert kv.judged_store_copy(EvilDict()) == {}
    assert kv.clean_knowledge_source(EvilDict())["document_id"] == ""
    assert kv.clean_version_meta(EvilDict())["id"] == ""
    with pytest.raises(ValueError):
        kv.judged_label(EvilStr("bogus"), "title")
    with pytest.raises(ValueError):
        kv.scope_text_or_raise(EvilStr("bogus"), "owner")

    class Vis(enum.Enum):
        ADMIN = "admin"

    with pytest.raises(ValueError):
        kv.judged_enum(EvilStr("bogus"), Vis, "visibility")
    assert kv.judged_visibility_or_private(
        EvilStr("bogus"), {"private", "public"}) == "private"


def test_secret_and_unsafe_never_ride():
    assert kv.judged_scope_text(SECRET) is None
    assert kv.judged_scope_text(BIDI) is None
    assert kv.judged_text_or_empty(SECRET) == ""
    assert kv.judged_identity_or_empty(SECRET) == ""
    assert kv.judged_tags([SECRET, BIDI, "ok"]) == ["ok"]
    assert kv.judged_roster([SECRET, "alice"]) == ["alice"]
    with pytest.raises(ValueError):
        kv.judged_label(SECRET, "title")
    meta = kv.clean_metadata({
        "title": SECRET, "passwd": "x", "access-token": "x",
        "apiKey": "x", "nested": {"note": SECRET, "keep": "v"},
        "ok": "v",
    })
    assert meta == {"title": None,
                    "nested": {"note": None, "keep": "v"},
                    "ok": "v"}
    src = kv.clean_knowledge_source(
        {"doc_id": SECRET, "text": SECRET, "score": 1.0})
    assert src["chunk_id"] == "" and src["snippet"] == ""
    hit = kv.clean_knowledge_hit({"doc_id": SECRET, "text": SECRET})
    assert hit["chunk_id"] is None and hit["text"] == ""
    ver = kv.clean_version_meta({"id": SECRET, "note": SECRET})
    assert ver["id"] == "" and ver["note"] == ""


def test_unbounded_shapes_bounded():
    assert len(kv.judged_owners(["a"] * 200000) or ()) <= 1000
    assert len(kv.clean_metadata(
        {f"k{i}": i for i in range(200000)})) <= 10000
    assert kv.judged_tags([""] * 500000 + ["ok"]) == []
    shared = {"leaf": "x" * 1000}
    for _ in range(6):
        shared = {"a": shared, "b": shared}
    assert len(str(kv.clean_metadata(shared))) < 200000
    assert kv.judged_scope_text(" " * 1000000 + "x") is None


def test_garbage_caps_and_giant_numbers_neutral():
    with pytest.raises(ValueError):
        kv.judged_label("x" * 5000, "title", cap="evil")
    with pytest.raises(ValueError):
        kv.judged_content("x" * 5000, cap=EvilInt(10))
    assert kv.judged_count_or_zero(5, cap="evil") == 0
    assert kv.clean_knowledge_source(
        {"text": "x" * 5000}, preview_chars="evil")["snippet"]
    assert kv.judged_confidence(10 ** 400) == 1.0
    assert kv.judged_confidence(-(10 ** 400)) == 0.0
    assert kv.judged_score_or_none(10 ** 400) is None
    meta = kv.clean_metadata(
        {"a": float("nan"), "b": float("inf"), "c": 10 ** 5000})
    assert meta == {"a": None, "b": None, "c": None}


def test_exact_numeric_and_legit_shapes_kept():
    assert kv.judged_page(EvilInt(5)) is None
    assert kv.judged_page(5) == 5
    assert kv.judged_count_or_zero(EvilInt(5)) == 0
    with pytest.raises(ValueError):
        kv.judged_confidence(EvilFloat(0.5))
    assert kv.judged_score_or_none(EvilFloat(1.5)) is None
    assert kv.judged_qualified_indices([0, 1], EvilInt(10)) == []
    # Legitimate shapes still pass.
    assert kv.judged_label("  季度报告  ", "title") == "季度报告"
    assert kv.judged_content("line1\nline2") == "line1\nline2"
    assert kv.judged_owners(["alice", "bob"]) == ("alice", "bob")
    assert kv.judged_tags(["a", "b"]) == ["a", "b"]
    assert kv.clean_metadata({"n": 3, "f": 1.5, "s": "v"}) == {
        "n": 3, "f": 1.5, "s": "v"}
    assert kv.clean_knowledge_source(
        {"doc_id": "d1", "text": "hello", "score": 0.5})["snippet"] \
        == "hello"
