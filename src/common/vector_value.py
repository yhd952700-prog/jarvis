"""Vector/embedding shape sole authority (vector-check 20261226).

Chunk record shape stays in ``chunk_value`` (embedding element
judgement is delegated there, never re-implemented); cosine stays
in ``cosine``. This module judges the remaining vector surfaces:
provider input texts and returned vector batches, dimension,
search threshold, timeout, index-meta and document summary fields.
Garbage is never str()-ified into a valid identity or vector.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional

from .chunk_value import MAX_EMBED_DIM, validated_embedding

MAX_TEXTS = 100_000
MAX_META_VALUE = 4096
_META_KEY_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,128}$")


def texts_or_raise(value: Any) -> list:
    """Provider input: a sequence of strings; a bare string is ONE
    text, never an iterable of characters to embed one by one."""
    if isinstance(value, (str, bytes)) or value is None:
        raise ValueError("texts must be a sequence of strings")
    try:
        items = list(value)
    except TypeError:
        raise ValueError("texts must be a sequence of strings") from None
    if len(items) > MAX_TEXTS:
        raise ValueError("too many texts")
    if any(not isinstance(item, str) for item in items):
        raise ValueError("texts must be strings")
    return items


def dimension_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("dimension must be a positive integer")
    if not 1 <= value <= MAX_EMBED_DIM:
        raise ValueError("dimension must be a positive integer")
    return value


def validated_vectors(value: Any, expected: int) -> list:
    """Provider-returned batch: count matches inputs, every vector
    non-empty finite numbers (chunk_value authority), one shared
    dimension -- mixed dimensions would silently skip in search."""
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise ValueError("vectors must be a list")
    if len(value) != expected:
        raise ValueError("vector count does not match input count")
    out = []
    dim = None
    for item in value:
        vector = validated_embedding(item)
        if not vector:
            raise ValueError("embedding must not be empty")
        if dim is None:
            dim = len(vector)
        elif len(vector) != dim:
            raise ValueError("embedding dimensions differ within batch")
        out.append(vector)
    return out


def threshold_or_raise(value: Any) -> Optional[float]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("threshold must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("threshold must be a finite number")
    return number


def rrf_k_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= 10000:
        raise ValueError("rrf_k must be a positive integer")
    return value


def timeout_or_default(raw: Any, default: float,
                       low: float, high: float) -> float:
    try:
        value = float(raw) if isinstance(raw, str) and raw.strip() else default
    except (TypeError, ValueError):
        return default
    if not math.isfinite(value):
        return default
    return max(low, min(value, high))


def index_meta_items(values: Any) -> list:
    """Index-meta write shape: token keys; string/int/finite-float/
    bool values only (embedding_dim is an int by design). None and
    containers are rejected, never stored as repr/'None'."""
    items = []
    for key, value in dict(values).items():
        if not isinstance(key, str) or not _META_KEY_RE.match(key):
            raise ValueError("index meta key must be a token")
        if isinstance(value, str):
            text = value
        elif isinstance(value, bool):
            text = str(value)
        elif isinstance(value, int):
            text = str(value)
        elif isinstance(value, float) and math.isfinite(value):
            text = repr(value)
        else:
            raise ValueError("index meta value must be a scalar")
        if len(text) > MAX_META_VALUE:
            raise ValueError("index meta value too long")
        items.append((key, text))
    return items


def meta_text_or_none(*values: Any) -> Optional[str]:
    for value in values:
        if isinstance(value, str) and value:
            return value
    return None


def page_count_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 10_000_000 else None


def token_limit_or_raise(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 0 <= value <= 1000:
        raise ValueError("limit must be a non-negative integer")
    return value


# Qdrant audit (20261229, Apache-2.0 design): payload filtering is
# part of search, not a post-filter -- and tenant isolation only
# counts as an exact must clause on space_id. A space mentioned in
# should/must_not, a missing space, or garbage clause shapes never
# authorise a search that could cross Spaces.


MAX_FILTER_CONDITIONS = 64
_FILTER_CLAUSES = ("must", "should", "must_not")


def judged_payload_filter(value: Any, space_id: Any) -> Optional[dict]:
    if not isinstance(space_id, str) or not space_id:
        return None
    if not isinstance(value, dict) or not value:
        return None
    if any(key not in _FILTER_CLAUSES for key in value):
        return None
    total = 0
    out: dict = {}
    space_pinned = False
    for clause in _FILTER_CLAUSES:
        if clause not in value:
            continue
        conditions = value[clause]
        if not isinstance(conditions, list) or not conditions:
            return None
        total += len(conditions)
        if total > MAX_FILTER_CONDITIONS:
            return None
        judged = []
        for condition in conditions:
            if not isinstance(condition, dict) \
                    or set(condition) != {"key", "match"}:
                return None
            key, match = condition["key"], condition["match"]
            if not isinstance(key, str) or not _META_KEY_RE.match(key):
                return None
            if isinstance(match, bool) or isinstance(match, str):
                if isinstance(match, str) and len(match) > MAX_META_VALUE:
                    return None
            elif isinstance(match, int):
                pass
            elif isinstance(match, float) and math.isfinite(match):
                pass
            else:
                return None
            if clause == "must" and key == "space_id" and match == space_id:
                space_pinned = True
            judged.append({"key": key, "match": match})
        out[clause] = judged
    if not space_pinned:
        return None
    return out


def payload_filter_may_search(value: Any, space_id: Any) -> bool:
    return judged_payload_filter(value, space_id) is not None


# Milvus audit (20261229, Apache-2.0 design): consistency is a
# per-search choice with four exact levels -- strong reads the
# latest write, bounded/session/eventual may lag. Only strong may
# claim "latest"; a weaker level silently presented as fresh is
# how a just-saved memory "disappears" from search. Bounded needs
# its staleness bound and session needs its session id; garbage
# levels never read as any consistency.
CONSISTENCY_LEVELS = ("strong", "bounded", "session", "eventual")
MAX_BOUNDED_STALENESS_MS = 86_400_000


def judged_consistency(level: Any, *, bounded_ms: Any = None,
                       session_id: Any = None) -> Optional[str]:
    if type(level) is not str or level not in CONSISTENCY_LEVELS:
        return None
    if level == "bounded":
        if isinstance(bounded_ms, bool) \
                or not isinstance(bounded_ms, int) \
                or not 1 <= bounded_ms <= MAX_BOUNDED_STALENESS_MS:
            return None
    if level == "session":
        if not isinstance(session_id, str) or not session_id \
                or len(session_id) > MAX_META_VALUE:
            return None
    return level


def search_may_claim_latest(level: Any, **kwargs: Any) -> bool:
    return judged_consistency(level, **kwargs) == "strong"


# Chroma audit (20261229, Apache-2.0 design): a collection is
# bound to the embedding function, dimension and distance metric
# it was created with. Querying old vectors with a new embedding
# model -- even at the same dimension -- returns confident
# garbage, not an error. Model/metric changes mean re-embed into
# a new collection; garbage bindings never read as a match.
DISTANCE_METRICS = ("l2", "ip", "cosine")


def _binding_model(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value.strip() \
            or len(value) > MAX_META_VALUE:
        return None
    return value


def _binding_dim(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int) \
            or not 1 <= value <= MAX_EMBED_DIM:
        return None
    return value


def judged_collection_query(*, collection_model: Any,
                            collection_dim: Any,
                            collection_metric: Any,
                            query_model: Any,
                            query_dim: Any,
                            query_metric: Any) -> Optional[str]:
    stored_model = _binding_model(collection_model)
    asked_model = _binding_model(query_model)
    stored_dim = _binding_dim(collection_dim)
    asked_dim = _binding_dim(query_dim)
    if stored_model is None or asked_model is None \
            or stored_dim is None or asked_dim is None \
            or collection_metric not in DISTANCE_METRICS \
            or query_metric not in DISTANCE_METRICS:
        return None
    if stored_model != asked_model:
        return "refuse_model_mismatch"
    if stored_dim != asked_dim:
        return "refuse_dimension_mismatch"
    if collection_metric != query_metric:
        return "refuse_metric_mismatch"
    return "match"


def collection_may_query(**kwargs: Any) -> bool:
    return judged_collection_query(**kwargs) == "match"

# FAISS audit (20261229, MIT design): index choice is a recall /
# latency / memory trade, never a default. Flat is exact and needs
# no training; IVF/PQ must be trained before add/search and nprobe
# is bounded by nlist (nprobe=1 on a huge nlist silently collapses
# recall); PQ subquantizers must divide the dimension; HNSW ef is
# bounded; cosine only on normalized vectors (else it is raw inner
# product wearing a cosine label). The index itself has no tenant
# filter, so search also requires the Space filter pinned exactly
# (Qdrant batch) -- an unpinned index search could cross Spaces.


INDEX_TYPES = ("flat", "ivf_flat", "ivf_pq", "pq", "hnsw")
INDEX_METRICS = ("l2", "ip", "cosine")
MAX_NLIST = 1_000_000
MAX_EF_SEARCH = 10_000


def _bounded_int(value: Any, low: int, high: int) -> bool:
    return not isinstance(value, bool) and isinstance(value, int) \
        and low <= value <= high


def judged_vector_index(index_type: Any, *, metric: Any,
                        dimension: Any, trained: Any,
                        space_filter_pinned: Any, nlist: Any = None,
                        nprobe: Any = None, pq_m: Any = None,
                        ef_search: Any = None,
                        normalized: Any = False) -> Optional[dict]:
    if index_type not in INDEX_TYPES or metric not in INDEX_METRICS:
        return None
    if space_filter_pinned is not True or not isinstance(trained, bool):
        return None
    try:
        dim = dimension_or_raise(dimension)
    except ValueError:
        return None
    if metric == "cosine" and normalized is not True:
        return None
    out = {"index_type": index_type, "metric": metric,
           "dimension": dim, "exact": index_type == "flat"}
    if index_type in ("ivf_flat", "ivf_pq"):
        if trained is not True:
            return None
        if not _bounded_int(nlist, 1, MAX_NLIST):
            return None
        if not _bounded_int(nprobe, 1, nlist):
            return None
        out.update(nlist=nlist, nprobe=nprobe)
    if index_type in ("ivf_pq", "pq"):
        if trained is not True:
            return None
        if not _bounded_int(pq_m, 1, dim) or dim % pq_m:
            return None
        out["pq_m"] = pq_m
    if index_type == "hnsw":
        if not _bounded_int(ef_search, 1, MAX_EF_SEARCH):
            return None
        out["ef_search"] = ef_search
    return out


def vector_index_may_search(index_type: Any, **kwargs: Any) -> bool:
    return judged_vector_index(index_type, **kwargs) is not None

# Weaviate audit (20261229, BSD-3 design; wl/ enterprise not taken):
# hybrid search fuses BM25 keyword and vector scores by alpha --
# 0 is keyword-only, 1 is vector-only, between is a real fusion
# needing BOTH sides present. An out-of-range or garbage alpha
# never guesses a fusion weight, and the tenant/Space filter is
# mandatory: hybrid recall without it crosses Spaces wider, not
# narrower, than either side alone.


def judged_hybrid_alpha(alpha: Any, space_id: Any,
                        has_keyword: Any,
                        has_vector: Any) -> Optional[str]:
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        return None
    weight = float(alpha)
    if not math.isfinite(weight) or not 0.0 <= weight <= 1.0:
        return None
    if not isinstance(has_keyword, bool) \
            or not isinstance(has_vector, bool):
        return None
    if not isinstance(space_id, str) or not space_id:
        return "refuse_no_space"
    if weight < 1.0 and not has_keyword:
        return "refuse_no_keyword"
    if weight > 0.0 and not has_vector:
        return "refuse_no_vector"
    if weight == 0.0:
        return "keyword_only"
    if weight == 1.0:
        return "vector_only"
    return "hybrid"


def hybrid_may_search(alpha: Any, space_id: Any,
                      has_keyword: Any, has_vector: Any) -> bool:
    return judged_hybrid_alpha(alpha, space_id, has_keyword,
                               has_vector) in (
        "hybrid", "keyword_only", "vector_only")


# LanceDB audit (20261229, Apache-2.0 design): versioned tables
# make every write a new version and old versions stay queryable
# (checkout/tag/restore), so a reproducible read must pin an exact
# version -- "latest" moves under the reader and is never a pin.
# A tag only counts once resolved to a real version within the
# table's history; future versions and garbage never read.
MAX_TABLE_VERSION = 1_000_000_000
_TAG_RE = re.compile(r"^tag:[A-Za-z0-9_.\\-]{1,128}$")


def judged_table_version(requested: Any, *, latest_version: Any,
                         reproducible: Any,
                         tag_version: Any = None) -> Optional[dict]:
    if not _bounded_int(latest_version, 1, MAX_TABLE_VERSION):
        return None
    if not isinstance(reproducible, bool):
        return None
    if requested == "latest":
        if reproducible:
            return None
        return {"version": latest_version, "pinned": False,
                "read_only": False}
    if isinstance(requested, str) and requested.startswith("tag:"):
        if not _TAG_RE.match(requested):
            return None
        version = tag_version
    else:
        version = requested
    if not _bounded_int(version, 1, latest_version):
        return None
    return {"version": version, "pinned": True,
            "read_only": version < latest_version}


def table_version_may_read(requested: Any, **kwargs: Any) -> bool:
    return judged_table_version(requested, **kwargs) is not None

# pgvector audit (20261229, PostgreSQL License design): vectors live
# beside relational rows, exact search is the default with perfect
# recall, and HNSW/IVFFlat are approximate trades. Indexable
# dimension is capped per column type (vector 2000, halfvec 4000,
# bit 64000, sparsevec 1000 non-zero) below the 16000 storable cap:
# a 3072-dim model must explicitly choose halfvec, never be silently
# truncated or switched. IVFFlat lists are trained from data, so an
# empty table cannot build one; HNSW needs no training. sparsevec
# has no IVFFlat. Space filter stays pinned exactly (Qdrant batch):
# a shared table without it could cross Spaces.


PGVECTOR_STORAGE_MAX = {"vector": 16000, "halfvec": 16000,
                        "bit": 64000, "sparsevec": 16000}
PGVECTOR_INDEX_MAX = {"vector": 2000, "halfvec": 4000,
                      "bit": 64000, "sparsevec": 1000}
PGVECTOR_INDEX_TYPES = ("none", "hnsw", "ivfflat")


def judged_pgvector_index(column_type: Any, *, dimension: Any,
                          index_type: Any,
                          space_filter_pinned: Any,
                          row_count: Any = None, lists: Any = None,
                          probes: Any = None,
                          ef_search: Any = None) -> Optional[dict]:
    if not isinstance(column_type, str) or column_type not in PGVECTOR_STORAGE_MAX:
        return None
    if not isinstance(index_type, str) or index_type not in PGVECTOR_INDEX_TYPES:
        return None
    if space_filter_pinned is not True:
        return None
    if not _bounded_int(dimension, 1,
                        PGVECTOR_STORAGE_MAX[column_type]):
        return None
    out = {"column_type": column_type, "dimension": dimension,
           "index_type": index_type, "exact": index_type == "none"}
    if index_type == "none":
        return out
    if dimension > PGVECTOR_INDEX_MAX[column_type]:
        return None
    if index_type == "hnsw":
        if not _bounded_int(ef_search, 1, MAX_EF_SEARCH):
            return None
        out["ef_search"] = ef_search
        return out
    # ivfflat: no sparsevec, lists trained from existing rows.
    if column_type == "sparsevec":
        return None
    if not _bounded_int(row_count, 1, 10 ** 12):
        return None
    if not _bounded_int(lists, 1, row_count):
        return None
    if not _bounded_int(probes, 1, lists):
        return None
    out.update(row_count=row_count, lists=lists, probes=probes)
    return out


def pgvector_index_may_build(column_type: Any, **kwargs: Any) -> bool:
    return judged_pgvector_index(column_type, **kwargs) is not None
