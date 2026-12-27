- **Hybrid search** combines BM25 keyword matches with vector similarity when both signals matter. For a `self_provided` vector, the application supplies `vector=query_embedding` for similarity and the text `query` for BM25.
- **Ranking options** address different goals. A reranker scores retrieved passages against the question. Boost can favor a property such as recency without excluding older results. MMR can reduce near-duplicates when selecting passages for context. Boost and MMR are GA in 1.39.

The examples below are alternatives: the first fetches a page (`offset + limit` is bounded by `QUERY_MAXIMUM_RESULTS`); the second reranks 20 candidates and keeps six for RAG. Reranking or applying MMR independently to each page cannot compare candidates across pages.

```python
from weaviate.classes.query import Filter, Rerank

eligible = Filter.by_property("category").equal("guides")
page = articles.query.hybrid(
    text, target_vector="body_vector", filters=eligible, limit=10, offset=20
)

# Requires the collection reranker configured in §2.
passages = articles.query.hybrid(
    question,
    target_vector="body_vector",
    filters=eligible,
    limit=20,
    rerank=Rerank(prop="body", query=question),
).objects[:6]
```
