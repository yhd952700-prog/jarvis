"""knowledge-check-j: shadow identity / sensitive-key / evil helper shapes."""
import math

import pytest

from src.common import knowledge_value as kv

SPLIT = "s.k-" + "A" * 30
SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *args):
        return "enterprise"

    def lower(self):
        return "enterprise"


def test_scope_identity_shadow_fold_and_refuse():
    assert kv.judged_scope_text("alice") == "alice"
    assert kv.judged_scope_text("ＡＬＩＣＥ") == "ALICE"
    assert kv.judged_scope_text("human:alice") == "alice"
    assert kv.judged_scope_text("human：alice") == "alice"
    for bad in ("agent:alice", "alice:ads", "alice::$DATA", "%61lice",
                "CON", "con.txt", "../alice", "alice/bob", "alice.",
                ".alice", "alice..bob", "role:admin", "global_legacy",
                "*", SPLIT):
        assert kv.judged_scope_text(bad) is None, bad
        assert kv.judged_identity_or_empty(bad) == "", bad
    assert kv.judged_scope_text("café") == "café"
    assert kv.judged_scope_text("llama3:8b") == "llama3:8b"
    assert kv.judged_scope_text("alice@example.com") == "alice@example.com"
    assert kv.judged_owners(["alice", "human:alice", "ＡＬＩＣＥ"]) == (
        "alice", "ALICE")
    assert kv.judged_roster(["read", "ｒｅａｄ", "alice", "human:alice"]) == [
        "read", "alice"]


def test_viewer_and_scope_shadow_space_owner():
    from src.ai.knowledge.service import Viewer
    from src.knowledge.documents import KnowledgeScope

    viewer = Viewer(principal="human:alice", subtree=("human:alice",),
                    space_id="ｓｐａｃｅ１")
    assert viewer.principal == "alice"
    assert viewer.space_id == "space1"
    assert viewer.can_see("ＡＬＩＣＥ", "private", "space1") is False
    assert viewer.can_see("alice", "private", "ｓｐａｃｅ１") is True
    assert viewer.can_write("human:alice", "space1") is True
    scope = KnowledgeScope(principal="alice", owners=("alice",),
                           space_id="ｓｐ－ａ")
    assert scope.space_id == "sp-a"
    assert scope.covers("human:alice", "sp-a") is True
    bad = KnowledgeScope(principal="alice", owners=("alice",),
                         space_id="agent:sp-a")
    assert bad.covers("alice", "sp-a") is False
    assert bad.covers("alice", "agent:sp-a") is False


def test_metadata_shadow_sensitive_dup_split_secret_negzero():
    meta = kv.clean_metadata({
        "ＴＯＫＥＮ": "abc", "ａｐｉＫｅｙ": "xyz",
        "t\u043eken": "abc", "GPU": 1, "gpu": 2, "ＧＰＵ": 3,
        "x": -0.0, "note": SPLIT, "ok": "hello"})
    assert meta == {"GPU": 1, "x": 0.0, "note": None, "ok": "hello"}
    assert math.copysign(1, meta["x"]) == 1
    assert math.copysign(1, kv.judged_score_or_none(-0.0)) == 1
    assert kv.judged_text_or_empty(SPLIT) == ""
    hit = kv.clean_knowledge_hit({
        "doc_id": "ｄｏｃ１", "text": "hi",
        "metadata": {"ＴＯＫＥＮ": "x", "document_id": "ｄｏｃ１"}})
    assert hit["chunk_id"] == "doc1"
    assert "ＴＯＫＥＮ" not in hit["metadata"]


def test_tags_and_visibility_shadow():
    assert kv.judged_tags(["GPU", "gpu", "ＧＰＵ", "café"]) == ["GPU", "café"]
    allowed = ("private", "team", "enterprise")
    assert kv.judged_visibility_or_private("ＥＮＴＥＲＰＲＩＳＥ", allowed) \
        == "enterprise"
    assert kv.judged_visibility_or_private(" enterprise ", allowed) \
        == "enterprise"


def test_service_helpers_evil_secret_shadow():
    from src.ai.knowledge.memory import _normalize_scope
    from src.ai.knowledge.service import (
        KnowledgeError, _clean_identifier, _clean_title,
        _normalize_doc_key, _normalize_visibility)

    with pytest.raises(KnowledgeError):
        _normalize_visibility(EvilStr("private"), "private")
    assert _normalize_visibility("ＥＮＴＥＲＰＲＩＳＥ", "private") \
        == "enterprise"
    assert _normalize_visibility(None, "ＥＮＴＥＲＰＲＩＳＥ") == "enterprise"
    assert _normalize_visibility(None, "garbage") == "private"
    assert _normalize_scope("ＥＮＴＥＲＰＲＩＳＥ") == "enterprise"
    with pytest.raises(KnowledgeError):
        _clean_identifier(SECRET, "f", 100)
    with pytest.raises(KnowledgeError):
        _clean_identifier("a\u202eb", "f", 100)
    with pytest.raises(KnowledgeError):
        _clean_title(SECRET, "fb")
    assert _normalize_doc_key("ＡＢＣ", "fb") == "abc"
    long_a = _normalize_doc_key("a" * 200 + "X", "fb")
    long_b = _normalize_doc_key("a" * 200 + "Y", "fb")
    assert long_a != long_b and len(long_a) <= 200


def test_expiry_and_version_timestamp_canonical():
    from src.ai.knowledge.service import KnowledgeError, _normalize_expiry

    assert _normalize_expiry("２０２７-０１-０１") == "2027-01-01T23:59:59"
    with pytest.raises(KnowledgeError):
        _normalize_expiry("9999-12-31")
    with pytest.raises(KnowledgeError):
        _normalize_expiry(EvilStr("2027-01-01"))
    assert kv.clean_version_meta(
        {"created_at": "0001-01-01T00:00:00Z"})["created_at"] is None
    assert kv.clean_version_meta(
        {"created_at": "20261228"})["created_at"] is None
    assert kv.clean_version_meta(
        {"created_at": "２０２６-１２-２８T00:00:00Z"})["created_at"] is None
    assert kv.clean_version_meta(
        {"created_at": "2026-12-28T00:00:00Z"})["created_at"] \
        == "2026-12-28T00:00:00Z"
