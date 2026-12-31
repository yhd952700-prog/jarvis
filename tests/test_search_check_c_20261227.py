"""search-check-c guards: residual search entrances fail-closed."""
import os
import sys
import tempfile
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_working_memory_search_empty_and_container_content():
    from src.ai.memory.working_memory import WorkingMemory, WorkingMemoryItem
    wm = WorkingMemory()
    wm._items["a"] = WorkingMemoryItem(
        id="a", content="hello world", tags="secret-tag")
    wm._items["b"] = WorkingMemoryItem(
        id="b", content={"api_key": "SECRET123"}, tags=["x"])
    assert wm.search("") == []
    assert wm.search("   ") == []
    assert wm.search({"x": 1}) == []
    assert [i.id for i in wm.search("hello")] == ["a"]
    # container content repr (with secret) is not searchable
    assert wm.search("SECRET123") == []
    # bare-string tags are ONE tag, never substring
    assert wm.get_by_tag("secret") == []
    assert [i.id for i in wm.get_by_tag("secret-tag")] == ["a"]
    assert wm.get_by_tag({"x": 1}) == []


def test_kernel_search_memory_container_query():
    from src.ai.tools.kernel_tools import make_tools
    tools = make_tools("user-alice")
    fn = [t for t in tools if t.name == "search_memory"][0].fn
    out = fn({"api_key": "SECRET123"})
    assert "SECRET123" not in out
    assert "请提供 query" in out
    assert "请提供 query" in fn("")
    assert "过长" in fn("x" * 3000)


def test_cross_bot_garbage_identity_no_crash():
    os.environ.setdefault(
        "JARVIS_ACCOUNT_MEMORY_DB",
        os.path.join(tempfile.mkdtemp(), "mem.db"))
    from src.gateway import account_memory as A
    assert A.search_memories_cross_bot({"x": "SECRET"}, "hello") == []
    assert A.search_memories_cross_bot(
        "alice", "hello", space_id={"x": "SECRET"}) == []
    assert A.search_memories_cross_bot(
        "alice", "hello", reader_bot_id={"x": 1}) == []
    assert A.search_memories_cross_bot("alice", {"x": 1}) == []
    assert A._bot_id_of_entry({"tags": "bot:evil"}) == "evil"
    assert A._bot_id_of_entry({"tags": [{"x": "SECRET"}]}) == ""
    assert A._bot_id_of_entry("garbage") == ""


def test_files_merged_search_no_secret_ride():
    from src.gateway import files as F
    import src.api.routes.knowledge as K
    ctx = MagicMock()
    ctx.principal = "alice"
    ctx.subtree = ("alice",)
    ctx.is_root = False
    with patch.object(K, "_scope_from_account_context",
                      return_value=object()), \
            patch.object(K, "_apply_space_context",
                         return_value=object()):
        with patch("src.knowledge.documents.get_knowledge_service",
                   side_effect=RuntimeError("boom SECRET123")):
            entries, status, note = F._search_knowledge_library(
                "q", ctx, 5)
            assert status == "unavailable" and "SECRET123" not in note
        svc = MagicMock()
        svc.search.return_value = ["garbage"]
        with patch("src.knowledge.documents.get_knowledge_service",
                   return_value=svc):
            entries, status, note = F._search_knowledge_library(
                "q", ctx, 5)
            assert status == "unavailable"
        svc.search.return_value = {
            "enabled": False, "message": {"api_key": "SECRET123"}}
        with patch("src.knowledge.documents.get_knowledge_service",
                   return_value=svc):
            entries, status, note = F._search_knowledge_library(
                "q", ctx, 5)
            assert "SECRET123" not in note
        svc.search.return_value = {"hits": "abc"}
        with patch("src.knowledge.documents.get_knowledge_service",
                   return_value=svc):
            assert F._search_knowledge_library("q", ctx, 5)[1] == "empty"


def test_search_tags_clean():
    from src.common.search_value import search_tags_clean
    assert search_tags_clean("one-tag") == ["one-tag"]
    assert search_tags_clean(["a", {"x": "SECRET"}, 3, "b"]) == ["a", "b"]
    assert search_tags_clean({"x": 1}) == []
    assert len(search_tags_clean(["t"] * 500)) == 100
