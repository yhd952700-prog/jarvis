"""B-12 知识双路收敛守卫（2026-12-19）。

- rag_pipeline/retriever 已删：模块不可导入、包导出无此名、
  authority 登记无 rag 条目（生产调用十查归零后删除）；
- 向量唯一后端本地 SQLite：select 恒 local_sqlite，显式
  qdrant fail-closed 明示退役（数据不删、不静默空库）；
- qdrant_store 已删；status 兼容字段 qdrant_reachable 恒 False。
"""
from __future__ import annotations

import importlib

import pytest


def test_rag_pipeline_and_retriever_deleted():
    for name in ("src.knowledge.rag_pipeline",
                 "src.knowledge.retriever",
                 "src.knowledge.qdrant_store"):
        with pytest.raises(ModuleNotFoundError):
            importlib.import_module(name)
    import src.knowledge as knowledge

    assert not hasattr(knowledge, "RAGPipeline")
    assert not hasattr(knowledge, "Retriever")
    assert "RAGPipeline" not in knowledge.__all__
    assert "Retriever" not in knowledge.__all__


def test_authority_registry_single_path():
    from src.knowledge.authority import KNOWLEDGE_STORES

    ids = [store["id"] for store in KNOWLEDGE_STORES]
    assert "rag_pipeline_legacy" not in ids
    vector = next(s for s in KNOWLEDGE_STORES if s["id"] == "vector_index")
    assert "qdrant_store" not in vector["code"]
    assert "本地 SQLite" in vector["storage"]


def test_vector_backend_single_local_sqlite(monkeypatch, tmp_path):
    from src.knowledge import vector_store

    for value in (None, "auto", "local", "sqlite", "bogus"):
        if value is None:
            monkeypatch.delenv("JARVIS_VECTOR_BACKEND", raising=False)
        else:
            monkeypatch.setenv("JARVIS_VECTOR_BACKEND", value)
        assert vector_store.select_vector_backend() == "local_sqlite"

    monkeypatch.setenv("JARVIS_VECTOR_BACKEND", "qdrant")
    with pytest.raises(RuntimeError, match="已退役"):
        vector_store.select_vector_backend()
    vector_store.reset_vector_store()
    with pytest.raises(RuntimeError, match="已退役"):
        vector_store.get_vector_store(str(tmp_path / "v.sqlite3"))

    monkeypatch.setenv("JARVIS_VECTOR_BACKEND", "local")
    vector_store.reset_vector_store()
    store = vector_store.get_vector_store(str(tmp_path / "v.sqlite3"))
    try:
        assert store.backend == "local_sqlite"
    finally:
        vector_store.reset_vector_store()
        store.close()


def test_status_compat_fields(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_VECTOR_BACKEND", "local")
    from src.knowledge import vector_store
    from src.knowledge.documents import KnowledgeDocumentService
    from src.knowledge.vector_store import PersistentVectorStore

    vector_store.reset_vector_store()
    service = KnowledgeDocumentService(
        vector_store=PersistentVectorStore(str(tmp_path / "v.sqlite3")))
    status = service.status()
    assert status["vector_backend"] == "local_sqlite"
    assert status["qdrant_reachable"] is False
