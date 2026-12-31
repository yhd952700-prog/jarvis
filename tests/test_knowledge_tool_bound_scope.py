"""Knowledge tool bound-scope: Space Bot must search/ingest in its Space.

Chat tool execution and agent runs bind the runtime Space scope for the
whole activity; the knowledge tools ignored it, so a Bot in a Space could
not find that Space's documents and ingested text landed in global_legacy.
"""
from __future__ import annotations

from src.ai.runtime_scope import bind_space_scope
from src.knowledge import tool
from src.knowledge.documents import KnowledgeDocumentService
from src.knowledge.vector_store import VectorStore


class _FakeEmbedder:
    name = "fake"
    model = "fake-1"
    local_fallback = False
    local_model = False

    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def _svc(monkeypatch):
    svc = KnowledgeDocumentService(
        vector_store=VectorStore(), embedder=_FakeEmbedder()
    )
    monkeypatch.setattr(tool, "get_knowledge_service", lambda: svc)
    return svc


def test_bound_space_search_sees_space_docs_not_other_space(monkeypatch):
    svc = _svc(monkeypatch)
    svc.ingest("甲公司机密报价单", doc_id="quote",
               owner_account_id="alice", space_id="sp-a")
    svc.ingest("乙公司手册", doc_id="quote",
               owner_account_id="alice", space_id="sp-b")
    with bind_space_scope("sp-a", agent_id="bot-1", actor_id="alice"):
        found = tool.knowledge_search("报价")
    spaces = [(h["metadata"].get("space_id") or "") for h in found["results"]]
    assert spaces == ["sp-a"]


def test_bound_space_ingest_lands_in_space_not_legacy(monkeypatch):
    svc = _svc(monkeypatch)
    with bind_space_scope("sp-a", agent_id="bot-1", actor_id="alice"):
        out = tool.knowledge_ingest_text("甲公司新制度全文", title="制度")
        found = tool.knowledge_search("制度")
    assert out["available"] is True
    assert svc.document_space(out["document_id"]) == "sp-a"
    assert svc.document_owner(out["document_id"]) == "alice"
    assert any(
        (h["metadata"].get("space_id") or "") == "sp-a"
        for h in found["results"]
    )
    # Unbound (legacy) search must not see the Space document.
    legacy = tool.knowledge_search("制度")
    assert all(
        (h["metadata"].get("space_id") or "") == ""
        for h in legacy["results"]
    )


def test_bound_scope_wins_over_explicit_other_space(monkeypatch):
    svc = _svc(monkeypatch)
    svc.ingest("乙公司手册内容", doc_id="quote",
               owner_account_id="alice", space_id="sp-b")
    with bind_space_scope("sp-a", agent_id="bot-1", actor_id="alice"):
        found = tool.knowledge_search(
            "手册", owner_account_id="alice", space_id="sp-b"
        )
        out = tool.knowledge_ingest_text(
            "不应落入乙公司", title="x",
            owner_account_id="alice", space_id="sp-b",
        )
    assert found["results"] == []
    assert svc.document_space(out["document_id"]) == "sp-a"


def test_bound_global_keeps_legacy_behaviour(monkeypatch):
    svc = _svc(monkeypatch)
    with bind_space_scope("", agent_id="bot-1"):
        out = tool.knowledge_ingest_text("无归属历史文本", title="legacy")
    assert svc.document_space(out["document_id"]) == ""
