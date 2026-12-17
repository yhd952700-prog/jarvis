"""Knowledge 收敛：Space 隔离 fail-closed 跨 Space 读拒测（2026-12-17）。

覆盖向量 RAG、企业知识库、长期记忆、工具面、Legacy retriever、
回填幂等与权威登记。全部 tmp 隔离，不写工作区数据。
"""

from __future__ import annotations

import json
import sqlite3

import pytest

from src.ai.knowledge import service
from src.ai.knowledge.memory import create_memory, get_memory, list_memories
from src.ai.knowledge.service import KnowledgeError, Viewer
from src.knowledge.authority import KNOWLEDGE_STORES, stores_by_role
from src.knowledge.documents import KnowledgeDocumentService, KnowledgeScope
from src.knowledge.vector_store import VectorStore


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_ENTERPRISE_DB", str(tmp_path / "kb.sqlite3")
    )
    monkeypatch.setenv(
        "JARVIS_KNOWLEDGE_MEMORY_DB", str(tmp_path / "memory.sqlite3")
    )
    monkeypatch.setenv("JARVIS_KNOWLEDGE_FILES_DIR", str(tmp_path / "files"))
    return tmp_path


class _FakeEmbedder:
    name = "fake"
    model = "fake-1"
    local_fallback = False
    local_model = False

    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


def _vector_service() -> KnowledgeDocumentService:
    return KnowledgeDocumentService(
        vector_store=VectorStore(), embedder=_FakeEmbedder()
    )


def _scope(space_id, principal="alice"):
    return KnowledgeScope(
        principal=principal,
        owners=(principal,),
        include_unowned=True,
        owns_legacy=True,
        space_id=space_id,
    )


# ---------------------------------------------------------------------------
# 向量 RAG
# ---------------------------------------------------------------------------


def test_vector_cross_space_read_denied():
    svc = _vector_service()
    a = svc.ingest(
        "甲公司机密报价单内容",
        doc_id="quote",
        owner_account_id="alice",
        space_id="sp-a",
    )
    svc.ingest(
        "乙公司公开手册内容",
        doc_id="quote",
        owner_account_id="alice",
        space_id="sp-b",
    )
    svc.ingest("无归属历史文档", doc_id="legacy", owner_account_id="alice")

    # 同名文档跨 Space 独立 id，互不覆盖
    hits_a = svc.search("报价", abstain=False, scope=_scope("sp-a"))["hits"]
    assert [hit["metadata"]["space_id"] for hit in hits_a] == ["sp-a"]
    hits_b = svc.search("手册", abstain=False, scope=_scope("sp-b"))["hits"]
    assert [hit["metadata"]["space_id"] for hit in hits_b] == ["sp-b"]
    # global_legacy 不进任何 Space；显式 "" 只看 legacy
    hits_legacy = svc.search("历史", abstain=False, scope=_scope(""))["hits"]
    assert [hit["metadata"]["space_id"] for hit in hits_legacy] == [""]

    listed = svc.list_documents(scope=_scope("sp-a"))["documents"]
    assert [doc["space_id"] for doc in listed] == ["sp-a"]

    # 跨 Space 读分块/删除与不存在同形
    assert svc.document_chunks(a["document_id"], scope=_scope("sp-b"))[
        "count"
    ] == 0
    denied = svc.delete_document(a["document_id"], scope=_scope("sp-b"))
    assert denied["deleted"] is False and denied["not_found"] is True
    assert svc.document_chunks(a["document_id"], scope=_scope("sp-a"))[
        "count"
    ] == 1


def test_tool_default_fail_closed(monkeypatch):
    from src.knowledge import tool

    svc = _vector_service()
    svc.ingest(
        "甲公司机密报价单内容",
        doc_id="quote",
        owner_account_id="alice",
        space_id="sp-a",
    )
    svc.ingest("无归属历史文档", doc_id="legacy")
    monkeypatch.setattr(tool, "get_knowledge_service", lambda: svc)

    # 无身份工具调用只看 global_legacy，搜不到账号/Space 文档
    found = tool.knowledge_search("报价")
    assert found["results"] == [] or all(
        (hit["metadata"].get("space_id") or "") == ""
        for hit in found["results"]
    )
    # 显式 owner+Space 才看得到
    found = tool.knowledge_search(
        "报价", owner_account_id="alice", space_id="sp-a"
    )
    assert any(
        hit["metadata"].get("space_id") == "sp-a"
        for hit in found["results"]
    )
    # 显式错 Space 看不到
    found = tool.knowledge_search(
        "报价", owner_account_id="alice", space_id="sp-b"
    )
    assert found["results"] == []


def test_retriever_legacy_default_fail_closed():
    from src.knowledge.retriever import Retriever

    store = VectorStore()
    store.insert(
        "doc-a#0",
        [1.0, 0.0],
        {
            "text": "甲公司机密",
            "owner_account_id": "alice",
            "space_id": "sp-a",
            "document_id": "doc-a",
        },
    )
    store.insert(
        "doc-legacy#0",
        [1.0, 0.0],
        {"text": "历史文档", "document_id": "doc-legacy"},
    )
    class _Pipeline:
        def embed(self, text):
            return [1.0, 0.0]

    retriever = Retriever(store, embedding_pipeline=_Pipeline())
    hits = retriever.retrieve("机密")
    assert hits["sources"] == ["doc-legacy#0"]
    hits = retriever.retrieve("机密", owners=("alice",), space_id="sp-a")
    assert hits["sources"] == ["doc-a#0"]


# ---------------------------------------------------------------------------
# 企业知识库 + 长期记忆
# ---------------------------------------------------------------------------

ALICE_A = Viewer("alice", ("alice",), False, space_id="sp-a")
ALICE_B = Viewer("alice", ("alice",), False, space_id="sp-b")
ALICE_LEGACY = Viewer("alice", ("alice",), False)


def _ingest_enterprise(viewer, text="甲公司制度全文检索内容。", **overrides):
    params = {
        "text": text,
        "title": "制度",
        "doc_key": "policy",
        "category_id": "cat_enterprise",
        "visibility": "enterprise",
    }
    params.update(overrides)
    return service.ingest_text(viewer, **params)


def test_enterprise_cross_space_read_denied():
    created = _ingest_enterprise(ALICE_A)
    assert created["space_id"] == "sp-a"
    assert created["doc_key"] == "policy"

    # enterprise 可见性不跨 Space：列表/检索/单查全拒
    assert service.list_documents(ALICE_B)["total"] == 0
    assert service.search(ALICE_B, "制度")["count"] == 0
    with pytest.raises(KnowledgeError) as denied:
        service.get_document(ALICE_B, created["id"])
    assert denied.value.status == 404
    with pytest.raises(KnowledgeError):
        service.delete_document(ALICE_B, created["id"])

    # 本 Space 可见；legacy 口径（未带 Space）兼容可见
    assert service.list_documents(ALICE_A)["total"] == 1
    assert service.search(ALICE_A, "制度")["count"] >= 1
    assert service.get_document(ALICE_A, created["id"])["id"] == created["id"]

    # 同 doc_key 在另一 Space 是独立文档，不覆盖甲 Space 版本
    created_b = _ingest_enterprise(ALICE_B, text="乙公司制度全文检索内容。")
    assert created_b["id"] != created["id"]
    assert created_b["space_id"] == "sp-b"
    assert service.get_document(ALICE_A, created["id"])["current_version"] == 1


def test_enterprise_legacy_not_in_space():
    created = _ingest_enterprise(ALICE_LEGACY)
    assert created["space_id"] == ""
    assert service.list_documents(ALICE_A)["total"] == 0
    assert service.search(ALICE_A, "制度")["count"] == 0
    legacy_viewer = Viewer("alice", ("alice",), False, space_id="")
    assert service.list_documents(legacy_viewer)["total"] == 1


def test_lt_memory_cross_space_denied():
    created = create_memory(
        ALICE_A, content="甲公司客户偏好", scope="enterprise"
    )
    assert created["space_id"] == "sp-a"
    assert list_memories(ALICE_B)["total"] == 0
    with pytest.raises(KnowledgeError) as denied:
        get_memory(ALICE_B, created["id"])
    assert denied.value.status == 404
    assert list_memories(ALICE_A)["total"] == 1


# ---------------------------------------------------------------------------
# 回填幂等 + 权威登记
# ---------------------------------------------------------------------------


def test_backfill_unique_only_and_idempotent(isolated_store):
    from scripts.backfill_knowledge_space import unique_owned_space
    from src.ai.knowledge.store import (
        backfill_space_ids,
        connect,
        ensure_enterprise_schema,
        knowledge_db_path,
    )

    assert unique_owned_space(
        "alice", [{"owner": "alice", "space_id": "sp-a"}]
    ) == "sp-a"
    assert (
        unique_owned_space(
            "alice",
            [
                {"owner": "alice", "space_id": "sp-a"},
                {"owner": "alice", "space_id": "sp-b"},
            ],
        )
        is None
    )
    assert unique_owned_space("alice", []) is None

    created = _ingest_enterprise(ALICE_LEGACY)
    connection = connect(knowledge_db_path())
    try:
        ensure_enterprise_schema(connection)
        resolver = lambda owner: "sp-a" if owner == "alice" else None  # noqa: E731
        first = backfill_space_ids(connection, "kb_documents", resolver)
        connection.commit()
        second = backfill_space_ids(connection, "kb_documents", resolver)
        connection.commit()
        row = connection.execute(
            "SELECT space_id FROM kb_documents WHERE id = ?",
            (created["id"],),
        ).fetchone()
    finally:
        connection.close()
    assert first["filled"] == 1
    assert second["filled"] == 0  # 幂等
    assert row["space_id"] == "sp-a"
    # 回填后进 Space 可见、legacy 视图不可见
    assert service.list_documents(ALICE_A)["total"] == 1


def test_vector_mirror_sync_from_enterprise(isolated_store, tmp_path):
    from scripts.backfill_knowledge_space import _sync_vector_mirror

    enterprise_db = isolated_store / "kb.sqlite3"
    vector_db = tmp_path / "vectors.sqlite3"
    created = _ingest_enterprise(ALICE_A)
    connection = sqlite3.connect(str(vector_db))
    connection.execute(
        "CREATE TABLE knowledge_vectors"
        " (doc_id TEXT PRIMARY KEY, embedding TEXT, metadata TEXT)"
    )
    connection.execute(
        "INSERT INTO knowledge_vectors VALUES (?, ?, ?)",
        (
            "mirror#0",
            "[1.0]",
            json.dumps(
                {"enterprise_document_id": created["id"], "space_id": ""}
            ),
        ),
    )
    connection.commit()
    connection.close()

    dry = _sync_vector_mirror(enterprise_db, vector_db, apply=False)
    assert dry == {"scanned": 1, "updated": 1}
    applied = _sync_vector_mirror(enterprise_db, vector_db, apply=True)
    assert applied == {"scanned": 1, "updated": 1}
    again = _sync_vector_mirror(enterprise_db, vector_db, apply=True)
    assert again == {"scanned": 1, "updated": 0}  # 幂等


def test_authority_registry_single_authoritative():
    ids = [store["id"] for store in KNOWLEDGE_STORES]
    assert len(ids) == len(set(ids))
    authoritative = {store["id"] for store in stores_by_role("authoritative")}
    assert {"enterprise_kb", "enterprise_lt_memory", "account_memory"} <= (
        authoritative
    )
    legacy = {store["id"] for store in stores_by_role("legacy_readonly")}
    assert "memory_system_legacy" in legacy
    assert "knowledge_api_scaffold" in legacy
    # 向量索引是派生副本，不是第二权威
    vector = next(s for s in KNOWLEDGE_STORES if s["id"] == "vector_index")
    assert vector["role"] == "derived_replica"
    assert vector["space_field"]
