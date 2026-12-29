"""knowledge-check-l guards: synonym/leet sensitive metadata keys,
overlay identity, wrapped/leet visibility+enum, garbage-prefix
hiding, shadow row keys reading empty."""
import enum

from src.common import knowledge_value as kv


def test_synonym_leet_sensitive_metadata_keys_dropped():
    meta = kv.clean_metadata({
        "magic_link": "v", "invite_code": "v", "reset_code": "v",
        "verification_code": "v", "p@ssword": "v", "passw0rd": "v",
        "s3cret": "v", "author": "alice", "token_count": 3,
        "country_code": "US"})
    assert meta == {"author": "alice", "token_count": 3,
                    "country_code": "US"}


def test_overlay_identity_refused():
    assert kv.judged_scope_text("a\u0336lice") is None
    assert kv.judged_roster(["a\u0336lice", "alice"]) == ["alice"]
    assert kv.judged_scope_text("alice") == "alice"
    assert kv.judged_scope_text("café") == "café"


def test_wrapped_leet_visibility_and_enum():
    allowed = ("private", "team", "enterprise", "public")
    for raw in ("[enterprise]", "enterprise。", "«enterprise»",
                "enterpr1se"):
        assert kv.judged_visibility_or_private(raw, allowed) \
            == "enterprise", raw
    assert kv.judged_visibility_or_private("garbage", allowed) \
        == "private"

    class State(enum.Enum):
        ACTIVE = "active"

    assert kv.judged_enum("[active]", State, "state") is State.ACTIVE
    assert kv.judged_enum("act1ve", State, "state") is State.ACTIVE
    assert kv.judged_enum("active", State, "state") is State.ACTIVE


def test_garbage_prefix_hides_nothing():
    meta = kv.clean_metadata(
        {**{f"password{i}": "x" for i in range(1001)},
         "author": "alice"})
    assert meta.get("author") == "alice"
    assert kv.judged_roster(["!!"] * 10001 + ["alice"]) == ["alice"]
    assert kv.judged_qualified_indices(["x"] * 100 + [3], 10) == [3]


def test_shadow_row_keys_read_true_field():
    hit = kv.clean_knowledge_hit({"[doc_id]": "d1", "text": "hello"})
    assert hit["chunk_id"] == "d1"
    src = kv.clean_knowledge_source(
        {"doc_id。": "d1", "text": "hello", "score": 0.5})
    assert src["chunk_id"] == "d1" and src["score"] == 0.5
    ver = kv.clean_version_meta({"[id]": "v1", "version": 2})
    assert ver["id"] == "v1" and ver["version"] == 2
    # Exact key wins beside its shadow spelling.
    hit2 = kv.clean_knowledge_hit(
        {"doc_id": "real", "[doc_id]": "shadow", "text": "hi"})
    assert hit2["chunk_id"] == "real"


def test_email_identity_kept():
    # principal-check-o/knowledge-check-j: emails keep; the
    # redaction email shape must not read as a secret principal.
    assert kv.judged_scope_text("alice@example.com") \
        == "alice@example.com"
    assert kv.judged_roster(["alice@example.com"]) \
        == ["alice@example.com"]
