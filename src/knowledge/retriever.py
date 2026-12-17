"""Retriever for the RAG pipeline.（Legacy Adapter，只读；新检索走
KnowledgeDocumentService.search，见 authority.py。归属过滤
fail-closed：默认只看 global_legacy，显式传 owners/space_id 放宽。）

Responsible for:
- Query embedding generation via the Phase 2.1 provider registry
- Vector similarity search in the VectorStore
- Result ranking and context selection
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from .embedding import EmbeddingPipeline
from .vector_store import VectorStore


class Retriever:
    """Retrieves relevant context for a user query using embedding + vector search.

    Data Flow:
    User Query -> Embedding -> Vector Store Search -> Context Selection -> LLM Provider
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_pipeline: Optional[EmbeddingPipeline] = None,
        provider_name: str = "mock",
        top_k: int = 4,
        similarity_threshold: float = 0.3,
    ) -> None:
        self.vector_store = vector_store
        self.embedding_pipeline = embedding_pipeline
        self.provider_name = provider_name
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

    def _ensure_pipeline(self) -> EmbeddingPipeline:
        """Lazily build the embedding pipeline from ``provider_name`` if needed."""
        if self.embedding_pipeline is None:
            self.embedding_pipeline = EmbeddingPipeline(provider_key=self.provider_name)
        return self.embedding_pipeline

    def _filter_kwargs(self, owners, space_id) -> Dict[str, Any]:
        if owners is None and space_id is None:
            return {"owners": (), "include_unowned": True, "space_id": ""}
        return {"owners": owners, "include_unowned": True, "space_id": space_id}

    def _search(self, query_embedding, top_k, owners, space_id):
        """带归属过滤检索；旧 store 不认过滤参数时后过滤兜底。

        后过滤与 store 内过滤同口径（``_owner_visible``），fail-closed
        不因 store 老旧而放宽。
        """
        kwargs = self._filter_kwargs(owners, space_id)
        try:
            return self.vector_store.search(
                query_embedding,
                top_k=top_k,
                threshold=self.similarity_threshold,
                **kwargs,
            )
        except TypeError:
            from .vector_store import _owner_visible

            results = self.vector_store.search(
                query_embedding,
                top_k=max(top_k, 40),
                threshold=self.similarity_threshold,
            )
            return [
                hit
                for hit in results
                if _owner_visible(
                    hit[2],
                    kwargs["owners"],
                    kwargs["include_unowned"],
                    kwargs["space_id"],
                )
            ][:top_k]

    def retrieve(
        self,
        query: str,
        *,
        owners: Optional[Iterable[str]] = None,
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve relevant context chunks for a query.

        Args:
            query: The user query string.

        Returns:
            Dict with keys:
                - "sources": list of doc IDs that were retrieved
                - "context": concatenated context text from retrieved sources
                - "metadata": additional metadata about the retrieval operation
        """
        # Step 1: Generate embedding for the query
        query_embedding = self.embedding_pipeline.embed(query)

        # Step 2: Search the vector store
        search_results = self._search(
            query_embedding, self.top_k, owners, space_id
        )

        # Step 3: Extract sources and build context
        sources = []
        context_parts = []
        metadata = {
            "query": query,
            "top_k": self.top_k,
            "threshold": self.similarity_threshold,
            "results_count": len(search_results),
        }

        for doc_id, similarity, hit_meta in search_results:
            sources.append(doc_id)
            # In a real implementation, we'd fetch the original text from
            # a document store. Here we use the hit metadata as context.
            if hit_meta:
                context_parts.append(str(hit_meta))

        # Join context parts with a separator
        context = "\n\n".join(context_parts) if context_parts else ""

        return {
            "sources": sources,
            "context": context,
            "metadata": metadata,
        }

    def retrieve_with_scores(
        self,
        query: str,
        *,
        owners: Optional[Iterable[str]] = None,
        space_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieve with detailed similarity scores included.

        Returns additional score information for each source.
        """
        query_embedding = self.embedding_pipeline.embed(query)
        search_results = self._search(
            query_embedding, self.top_k, owners, space_id
        )

        sources_with_scores = []
        context_parts = []

        for doc_id, similarity, metadata in search_results:
            sources_with_scores.append(
                {"doc_id": doc_id, "similarity": round(similarity, 4)}
            )
            if metadata:
                context_parts.append(str(metadata))

        context = "\n\n".join(context_parts) if context_parts else ""

        return {
            "sources": sources_with_scores,
            "context": context,
            "metadata": {
                "query": query,
                "results_count": len(search_results),
                "threshold": self.similarity_threshold,
            },
        }

    async def search(
        self,
        query: str,
        limit: Optional[int] = None,
        *,
        owners: Optional[Iterable[str]] = None,
        space_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Async vector search returning a list of hit dicts.

        Each hit has ``chunk_id``, ``document_id``, ``score``, ``content`` and
        ``metadata`` keys -- the shape the RAG pipeline consumes.
        """
        top_k = limit or self.top_k
        query_embedding = self._ensure_pipeline().embed(query)
        search_results = self._search(
            query_embedding, top_k, owners, space_id
        )
        hits: List[Dict[str, Any]] = []
        for doc_id, similarity, metadata in search_results:
            hits.append(
                {
                    "chunk_id": doc_id,
                    "document_id": doc_id,
                    "score": similarity,
                    "content": str(metadata) if metadata else "",
                    "metadata": metadata or {},
                }
            )
        return hits

    def assemble_context(self, hits: List[Dict[str, Any]]) -> str:
        """Concatenate the ``content`` of retrieval hits into a context blob."""
        return "\n\n".join(h.get("content", "") for h in hits if h.get("content"))
