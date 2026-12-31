"""Real knowledge-base search for the tool surface.

The pre-existing agent "knowledge search" was a hardcoded dictionary: it always
returned canned paragraphs, even when the knowledge base was disabled. This
module performs an actual vector retrieval through
:class:`~src.knowledge.documents.KnowledgeDocumentService` and, when no
embedding provider is configured, reports *unavailable* instead of fabricating
results.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

from src.common.knowledge_value import (
    clean_knowledge_hit, judged_count_or_zero, judged_identity_or_empty,
    judged_text_or_empty,
)
from src.common.upgrade_value import judged_flag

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
    服务端校验）；只给 Space 时看该 Space 内共享条目。绑定
    runtime/memory Space 上下文时以绑定为准（见 _resolve_context）。
    """
    owner = judged_identity_or_empty(owner_account_id)
    space = None if space_id is None else judged_identity_or_empty(space_id)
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


def _resolve_context(
    owner_account_id: Optional[str], space_id: Optional[str]
) -> "tuple[Optional[str], Optional[str]]":
    """绑定上下文优先于显式参数（fail-closed）。

    聊天工具执行 / agent run / resident pump 已把经服务端校验的
    Space 绑进 runtime scope（聊天另绑 memory space context）；
    工具面此前不读绑定，Space 内 Bot 搜不到本 Space 文档、存入
    落 global_legacy。绑定存在时 Space 以绑定为准（global 桶 =
    ``""`` legacy），显式传他 Space 不构成跨 Space 上下文；
    actor 是 Principal 时 owner 以其为准。无绑定时显式参数口径
    不变（直接调用方须已在上游校验）。
    """
    owner = judged_identity_or_empty(owner_account_id) or None
    try:
        from src.ai.runtime_scope import GLOBAL_SPACE, Principal, current_scope

        bound = current_scope()
    except Exception:  # noqa: BLE001 - 绑定面不可用时退回显式/legacy，不放宽
        bound = None
        GLOBAL_SPACE = "global_legacy"  # noqa: N806
        Principal = ()  # type: ignore[assignment]
    if bound is not None:
        space = "" if bound.space == GLOBAL_SPACE else bound.space
        if isinstance(bound.actor, Principal):
            owner = bound.actor.id
        return owner, space
    try:
        from src.kernels.memory import current_memory_space_id

        memory_space = judged_identity_or_empty(current_memory_space_id())
    except Exception:  # noqa: BLE001
        memory_space = ""
    if memory_space:
        return owner, memory_space
    return owner, (None if space_id is None
                   else judged_identity_or_empty(space_id))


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
    if not isinstance(text, str):
        raise ValueError("knowledge_ingest_text requires non-empty text")
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("knowledge_ingest_text requires non-empty text")
    # 上限对齐 HTTP IngestRequest（knowledge sweep2）：工具面此前无界，
    # 模型一次调用可把任意大文本送进分块/嵌入。
    if len(clean_text) > 200_000:
        raise ValueError("knowledge_ingest_text text exceeds 200000 characters")
    if title is not None and (not isinstance(title, str)
                              or len(title) > 128):
        raise ValueError("knowledge_ingest_text title exceeds 128 characters")

    service = get_knowledge_service()
    try:
        owner, space = _resolve_context(owner_account_id, space_id)
        ingest_kwargs: Dict[str, Any] = {}
        if owner:
            ingest_kwargs["owner_account_id"] = owner
        if space is not None:
            ingest_kwargs["space_id"] = space
        outcome = service.ingest(
            clean_text,
            doc_id=(title or None),
            metadata={"source": "chat", "title": title or ""},
            **ingest_kwargs,
        )
    except EmbeddingUnavailableError as exc:
        return {
            "available": False,
            "reason": judged_text_or_empty(str(exc))[:500],
            "document_id": None,
            "chunks": 0,
        }
    if not isinstance(outcome, dict):
        outcome = {}
    return {
        "available": True,
        "reason": None,
        "document_id": judged_identity_or_empty(
            outcome.get("document_id")) or None,
        "chunks": judged_count_or_zero(outcome.get("chunks")),
        "vectors": judged_count_or_zero(outcome.get("vectors")),
        "deduplicated": judged_flag(outcome.get("deduplicated")),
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
    if not isinstance(query, str):
        raise ValueError("knowledge_search requires a non-empty query")
    clean_query = query.strip()
    if not clean_query:
        raise ValueError("knowledge_search requires a non-empty query")
    if len(clean_query) > 8000:
        raise ValueError("knowledge_search query exceeds 8000 characters")
    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise ValueError("knowledge_search top_k must be an integer")
    top_k = max(1, min(top_k, 20))
    if threshold is not None:
        if isinstance(threshold, bool) or not isinstance(
            threshold, (int, float)
        ) or not math.isfinite(float(threshold)) or not -1.0 <= float(threshold) <= 1.0:
            raise ValueError("knowledge_search threshold must be within -1..1")

    service = get_knowledge_service()
    try:
        found = service.search(
            clean_query,
            top_k=top_k,
            threshold=threshold,
            scope=_tool_scope(*_resolve_context(owner_account_id, space_id)),
        )
    except EmbeddingUnavailableError as exc:
        return {
            "available": False,
            "reason": judged_text_or_empty(str(exc))[:500],
            "query": clean_query,
            "results": [],
            "count": 0,
        }

    if not isinstance(found, dict):
        found = {}
    raw_hits = found.get("hits")
    results = [clean_knowledge_hit(hit) for hit in raw_hits[:100]
               if isinstance(hit, dict)] if isinstance(raw_hits, list) else []
    return {
        "available": True,
        "reason": None,
        "query": clean_query,
        "results": results,
        "count": judged_count_or_zero(found.get("count")) or len(results),
    }


__all__ = [
    "KnowledgeSearchUnavailable",
    "knowledge_ingest_text",
    "knowledge_search",
]
