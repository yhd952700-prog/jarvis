from src.common.vector_value import (
    judged_vector_index,
    vector_index_may_search,
)


def test_flat_exact_needs_no_training():
    judged = judged_vector_index(
        "flat", metric="l2", dimension=384, trained=False,
        space_filter_pinned=True)
    assert judged["exact"] is True
    assert vector_index_may_search(
        "flat", metric="l2", dimension=384, trained=False,
        space_filter_pinned=True) is True


def test_ivf_needs_training_and_bounded_nprobe():
    ok = dict(metric="ip", dimension=768, trained=True, nlist=4096,
              nprobe=16, space_filter_pinned=True)
    assert judged_vector_index("ivf_flat", **ok)["exact"] is False
    assert judged_vector_index(
        "ivf_flat", **{**ok, "trained": False}) is None
    assert judged_vector_index(
        "ivf_flat", **{**ok, "nprobe": 4097}) is None
    assert judged_vector_index(
        "ivf_flat", **{**ok, "nprobe": 0}) is None


def test_pq_m_must_divide_dimension_and_hnsw_ef_bounded():
    ok = dict(metric="l2", dimension=128, trained=True, nlist=1024,
              nprobe=8, pq_m=16, space_filter_pinned=True)
    assert judged_vector_index("ivf_pq", **ok) is not None
    assert judged_vector_index(
        "ivf_pq", **{**ok, "pq_m": 15}) is None
    hnsw = dict(metric="cosine", dimension=384, trained=False,
                ef_search=64, normalized=True,
                space_filter_pinned=True)
    assert judged_vector_index("hnsw", **hnsw) is not None
    assert judged_vector_index(
        "hnsw", **{**hnsw, "normalized": False}) is None
    assert judged_vector_index(
        "hnsw", **{**hnsw, "ef_search": 0}) is None


def test_garbage_and_unpinned_space_never_search():
    base = dict(metric="l2", dimension=384, trained=False,
                space_filter_pinned=True)
    for bad in (None, "", "Flat", "FLAT", "ivf", 1, True, []):
        assert judged_vector_index(bad, **base) is None
    assert judged_vector_index(
        "flat", **{**base, "space_filter_pinned": False}) is None
    assert judged_vector_index(
        "flat", **{**base, "dimension": True}) is None
    assert judged_vector_index(
        "flat", **{**base, "metric": "L2"}) is None
    assert vector_index_may_search("flat", **base) is True
    assert vector_index_may_search(
        "flat", **{**base, "space_filter_pinned": "yes"}) is False
