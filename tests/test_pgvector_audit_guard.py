from src.common.vector_value import (
    judged_pgvector_index,
    pgvector_index_may_build,
)


def test_exact_no_index_any_storable_dimension():
    judged = judged_pgvector_index(
        "vector", dimension=3072, index_type="none",
        space_filter_pinned=True)
    assert judged["exact"] is True
    assert judged_pgvector_index(
        "vector", dimension=16001, index_type="none",
        space_filter_pinned=True) is None


def test_index_dimension_limits_never_silently_switch_type():
    base = dict(index_type="hnsw", ef_search=40,
                space_filter_pinned=True)
    assert judged_pgvector_index(
        "vector", dimension=2000, **base) is not None
    # 3072-dim model cannot HNSW-index as vector; must explicitly
    # choose halfvec, never silently truncated or switched.
    assert judged_pgvector_index(
        "vector", dimension=3072, **base) is None
    assert judged_pgvector_index(
        "halfvec", dimension=3072, **base) is not None
    assert judged_pgvector_index(
        "halfvec", dimension=4001, **base) is None
    assert judged_pgvector_index(
        "sparsevec", dimension=1001, **base) is None


def test_ivfflat_needs_data_and_bounded_lists_probes():
    ok = dict(dimension=768, index_type="ivfflat", row_count=100000,
              lists=100, probes=10, space_filter_pinned=True)
    assert judged_pgvector_index("vector", **ok)["exact"] is False
    # IVFFlat on an empty table has no lists to train: recall lies.
    assert judged_pgvector_index(
        "vector", **{**ok, "row_count": 0}) is None
    assert judged_pgvector_index(
        "vector", **{**ok, "probes": 101}) is None
    assert judged_pgvector_index(
        "vector", **{**ok, "lists": 0}) is None
    # sparsevec has no IVFFlat in pgvector.
    assert judged_pgvector_index("sparsevec", **ok) is None


def test_garbage_and_unpinned_space_never_build():
    base = dict(dimension=384, index_type="hnsw", ef_search=40,
                space_filter_pinned=True)
    for bad in (None, "", "Vector", "vec", 1, True, []):
        assert judged_pgvector_index(bad, **base) is None
    assert judged_pgvector_index(
        "vector", **{**base, "space_filter_pinned": False}) is None
    assert judged_pgvector_index(
        "vector", **{**base, "dimension": True}) is None
    assert judged_pgvector_index(
        "vector", **{**base, "ef_search": 0}) is None
    assert pgvector_index_may_build("vector", **base) is True
    assert pgvector_index_may_build(
        "vector", **{**base, "index_type": "HNSW"}) is False
