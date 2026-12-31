"""knowledge-check-h: residual shapes in knowledge_value."""
from src.common import knowledge_value as kv

SECRET = "sk-" + "1234567890abcdefghij"


def test_invisible_mn_identity_and_legit_joiners():
    assert kv.judged_identity_or_empty("alice\u034f") == ""
    assert kv.judged_identity_or_empty("alice\ufe0f") == ""
    # ZWNJ/ZWJ are legitimate in names and emoji sequences.
    assert kv.judged_label("mi\u200ckhaham", "name") == "mi\u200ckhaham"
    body = "family \U0001f468\u200d\U0001f469\u200d\U0001f467 ok"
    assert kv.judged_content(body) == body
    assert kv.judged_text_or_empty("mi\u200ckhaham") == "mi\u200ckhaham"


def test_tags_caps_and_dedupe():
    assert kv.judged_tags(["a", "b"], cap=0) == []
    assert kv.judged_tags(["a", "b"], chars=0) == []
    assert kv.judged_tags(["a", "a", "b"]) == ["a", "b"]
    assert kv.judged_owners(["alice", "alice"]) == ("alice",)


def test_roster_default_judged():
    assert kv.judged_roster(None, default=(SECRET, "alice")) == ["alice"]
    assert kv.judged_roster(None, default="alice") == ["alice"]
    assert kv.judged_roster(["alice", "alice"]) == ["alice"]
    assert kv.judged_roster(None, default=None) is None


def test_store_copy_deep_and_secret_free():
    store = {"s1": {"owners": ["alice"], "api_key": SECRET},
             "note": SECRET, "role": "x"}
    cp = kv.judged_store_copy(store)
    cp["s1"]["owners"].append("mallory")
    assert store["s1"]["owners"] == ["alice"]
    assert SECRET not in repr(cp)
    assert cp["role"] == "x"


def test_version_meta_bounded_and_dated():
    meta = kv.clean_version_meta({
        "id": "v1", "content_hash": "x" * 5000,
        "created_at": "banana", "mime": "y" * 5000,
        "note": "z" * 5000, "chunk_count": 3})
    assert len(meta["content_hash"]) <= 256
    assert meta["created_at"] is None
    assert len(meta["mime"]) <= 128
    assert len(meta["note"]) <= 2000
    ok = kv.clean_version_meta({"created_at": "2026-01-01T00:00:00Z"})
    assert ok["created_at"] == "2026-01-01T00:00:00Z"
    future = kv.clean_version_meta(
        {"created_at": "2999-01-01T00:00:00Z"})
    assert future["created_at"] is None


def test_caps_defaults_and_metadata_bounds():
    assert kv.judged_max_chars("x", default="y") == 20000
    assert kv.judged_max_chars(None, default=-5) == 0
    assert kv.judged_max_chars(None, default=10 ** 9) == 2000000
    src = kv.clean_knowledge_source(
        {"doc_id": "d1", "text": "hello"}, preview_chars=0)
    assert src["snippet"] == ""
    meta = kv.clean_metadata({"x": 1e308, "a": 1, " a ": 2})
    assert meta.get("x") is None
    assert meta == {"a": 1, "x": None}
