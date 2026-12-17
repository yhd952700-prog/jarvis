"""Real knowledge-base search for the tool surface.

The pre-existing agent "knowledge search" was a hardcoded dictionary: it always
returned canned paragraphs, even when the knowledge base was disabled. This
module performs an actual vector retrieval through
:class:`~src.knowledge.documents.KnowledgeDocumentService` and, when no
embedding provider is configured, reports *unavailable* instead of fabricating
results.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .documents import KnowledgeScope, get_knowledge_service
from .embedding import EmbeddingUnavailableError


def _tool_scope(
    owner_account_id: Optional[str], space_id: Optional[str]
) -> KnowledgeScope:
    """工具面检索范围（fail-closed）。

    工具执行没有经核验的账号/Space 上下文时，只看 global_legacy
    （无归属历史），绝不全局检索各账号/Space 的文档——旧实现无
    scope 全局检索是跨账号/Space 泄漏面。调用方有真实上下文时
    显式传 ``owner_account_id`` / ``space_id``（Space 须已在上游
    服务端校验）；只给 Space 时看该 Space 内共享条目。
    """
    owner = str(owner_account_id or "").strip()
    space = None if space_id is None else str(space_id).strip()
    if owner:
        return KnowledgeScope(
            principal=owner,
            owners=(owner,),
            include_unowned=True,
            owns_legacy=False,
            space_id=space,
        )
    if space:
        return KnowledgeScope(
            principal="",
            owners=None,
            include_unowned=True,
            owns_legacy=False,
            space_id=space,
        )
    return KnowledgeScope(
        principal="",
        owners=(),
        include_unowned=True,
        owns_legacy=False,
        space_id="",
    )


class KnowledgeSearchUnavailable(RuntimeError):
    """The knowledge base cannot answer because no embedding provider exists."""


def knowledge_ingest_text(
    text: str,
    title: Optional[str] = None,
    owner_account_id: Optional[str] = None,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Ingest a block of text into the persisted knowledge index.

    The chat-side twin of the HTTP upload path for plain text: the caller
    hands over already-extracted text, the service chunks / embeds / stores
    it under the caller's document id (derived from ``title`` when given).
    When embeddings are not configured the result is ``available=False``
    with the honest reason -- nothing is silently dropped or faked.
    """
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("knowledge_ingest_text requires non-empty text")

    service = get_knowledge_service()
    try:
        ingest_kwargs: Dict[str, Any] = {}
        if str(owner_account_id or "").strip():
            ingest_kwargs["owner_account_id"] = str(owner_account_id).strip()
        if space_id is not None:
            ingest_kwargs["space_id"] = space_id
        outcome = service.ingest(
            clean_text,
            doc_id=(title or None),
            metadata={"source": "chat", "title": title or ""},
            **ingest_kwargs,
        )
    except EmbeddingUnavailableError as exc:
        return {
            "available": False,
            "reason": str(exc),
            "document_id": None,
            "chunks": 0,
        }
    return {
        "available": True,
        "reason": None,
        "document_id": outcome.get("document_id"),
        "chunks": outcome.get("chunks"),
        "vectors": outcome.get("vectors"),
        "deduplicated": bool(outcome.get("deduplicated")),
    }


def knowledge_search(
    query: str,
    top_k: int = 4,
    threshold: Optional[float] = None,
    owner_account_id: Optional[str] = None,
    space_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Search the persisted knowledge index and return honest chunk hits.

    Returns a dict with ``available`` (bool), ``reason`` (str | None), ``query``
    and ``results``. When embeddings are not configured, ``available`` is
    ``False`` and ``results`` is empty -- never simulated content.
    """
    clean_query = (query or "").strip()
    if not clean_query:
        raise ValueError("knowledge_search requires a non-empty query")

    service = get_knowledge_service()
    try:
        found = service.search(
            clean_query,
            top_k=top_k,
            threshold=threshold,
            scope=_tool_scope(owner_account_id, space_id),
        )
    except EmbeddingUnavailableError as exc:
        return {
            "available": False,
            "reason": str(exc),
            "query": clean_query,
            "results": [],
            "count": 0,
        }

    return {
        "available": True,
        "reason": None,
        "query": clean_query,
        "results": [
            {
                "chunk_id": hit.get("doc_id"),
                "document_id": (hit.get("metadata") or {}).get(
                    "document_id", hit.get("doc_id")
                ),
                "score": hit.get("score"),
                "text": hit.get("text"),
                "metadata": hit.get("metadata", {}),
            }
            for hit in found.get("hits", [])
        ],
        "count": found.get("count", 0),
    }


__all__ = [
    "KnowledgeSearchUnavailable",
    "knowledge_ingest_text",
    "knowledge_search",
]
