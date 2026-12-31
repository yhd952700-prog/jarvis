from src.common.vector_value import (
    collection_may_query,
    judged_collection_query,
)

BASE = dict(
    collection_model="embed-v1",
    collection_dim=384,
    collection_metric="cosine",
    query_model="embed-v1",
    query_dim=384,
    query_metric="cosine",
)


def test_exact_binding_may_query():
    assert judged_collection_query(**BASE) == "match"
    assert collection_may_query(**BASE) is True


def test_model_change_never_queries_old_vectors():
    changed = {**BASE, "query_model": "embed-v2"}
    assert judged_collection_query(**changed) == "refuse_model_mismatch"
    assert collection_may_query(**changed) is False


def test_dimension_and_metric_mismatch_refused():
    dim = {**BASE, "query_dim": 768}
    assert judged_collection_query(**dim) == "refuse_dimension_mismatch"
    metric = {**BASE, "query_metric": "l2"}
    assert judged_collection_query(**metric) == "refuse_metric_mismatch"
    assert collection_may_query(**dim) is False
    assert collection_may_query(**metric) is False


def test_garbage_never_reads_as_binding():
    for bad in (
        {**BASE, "collection_model": ""},
        {**BASE, "query_model": None},
        {**BASE, "collection_dim": True},
        {**BASE, "query_dim": "384"},
        {**BASE, "collection_metric": "Cosine"},
        {**BASE, "query_metric": "euclidean"},
        {**BASE, "query_dim": 0},
    ):
        assert judged_collection_query(**bad) is None
        assert collection_may_query(**bad) is False
