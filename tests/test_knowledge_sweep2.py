"""Knowledge sweep2: enterprise bounds, status path leak, metadata/tags caps."""
import json

import pytest
from pydantic import ValidationError


def test_enterprise_models_bounded():
    from src.gateway.knowledge_enterprise import (
        MemoryCreate,
        EnterpriseKnowledgeSearchRequest,
        TextIngest,
    )

    with pytest.raises(ValidationError):
        TextIngest(text="x" * 2_000_001)
    with pytest.raises(ValidationError):
        TextIngest(text="ok", tags=["t"] * 51)
    with pytest.raises(ValidationError):
        TextIngest(text="ok", tags=["t" * 65])
    with pytest.raises(ValidationError):
        TextIngest(text="ok", expiry_notice_days=3651)
    with pytest.raises(ValidationError):
        EnterpriseKnowledgeSearchRequest(query="q" * 8001)
    with pytest.raises(ValidationError):
        EnterpriseKnowledgeSearchRequest(query="q", top_k=51)
    with pytest.raises(ValidationError):
        EnterpriseKnowledgeSearchRequest(query="q", top_k=0)
    with pytest.raises(ValidationError):
        EnterpriseKnowledgeSearchRequest(query="q", min_score=1.5)
    with pytest.raises(ValidationError):
        MemoryCreate(content="x" * 20_001)
    with pytest.raises(ValidationError):
        MemoryCreate(content="ok", confidence=2.0)
    # in-bounds still accepted
    assert EnterpriseKnowledgeSearchRequest(query="q", top_k=50).top_k == 50
    assert MemoryCreate(content="ok", confidence=1.0).confidence == 1.0


def test_enterprise_status_no_store_paths(monkeypatch):
    from src.gateway import knowledge_enterprise as ke

    monkeypatch.setattr(
        ke.service, "status_counts", lambda viewer: {"documents": 0}
    )
    data = ke.knowledge_status(viewer=object())
    assert "memory_store" not in data
    assert "knowledge_store" not in data
    assert data["documents"] == 0


def test_ingest_metadata_total_cap():
    from src.api.routes.knowledge import IngestRequest

    with pytest.raises(ValidationError):
        IngestRequest(text="ok", metadata={"blob": "x" * 20_000})
    with pytest.raises(ValidationError):
        IngestRequest(text="ok", metadata={f"k{i}": i for i in range(65)})
    assert IngestRequest(text="ok", metadata={"source": "a.md"}).metadata


def test_dumps_tags_capped():
    from src.ai.knowledge.store import dumps_tags

    tags = json.loads(dumps_tags(["t" * 100] * 80))
    assert len(tags) <= 50
    assert all(len(t) <= 64 for t in tags)


def test_tool_surface_bounds():
    from src.knowledge.tool import knowledge_ingest_text, knowledge_search

    with pytest.raises(ValueError):
        knowledge_search("q" * 8001)
    with pytest.raises(ValueError):
        knowledge_search("q", top_k="many")
    with pytest.raises(ValueError):
        knowledge_search("q", threshold=float("nan"))
    with pytest.raises(ValueError):
        knowledge_ingest_text("x" * 200_001)
    with pytest.raises(ValueError):
        knowledge_ingest_text("ok", title="t" * 129)
