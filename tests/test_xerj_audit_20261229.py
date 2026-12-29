from src.common.index_value import (
    judged_local_index_claim,
    local_index_may_claim,
)

BASE = dict(owner_scoped=True, data_dir_separate=True,
            namespace_bound=True, embedder="lexical_local",
            embedder_download_consented=False, auth_disabled=False,
            loopback_only=True, source="public_source")


def test_scoped_local_index_may_claim():
    assert judged_local_index_claim(**BASE) == "indexed_local"
    assert local_index_may_claim(**BASE) is True
    kw = {**BASE, "embedder": "neural_local",
          "embedder_download_consented": True}
    assert judged_local_index_claim(**kw) == "indexed_local"


def test_release_binary_and_unscoped_refuse():
    # XERJ release binaries bundle proprietary Query-1 crates and
    # differ from the public Apache-2.0 source: never authority.
    kw = {**BASE, "source": "release_binary"}
    assert judged_local_index_claim(**kw) == \
        "refuse_release_binary_not_public_source"
    assert local_index_may_claim(**kw) is False
    kw = {**BASE, "owner_scoped": False}
    assert judged_local_index_claim(**kw) == "refuse_unscoped_index"
    kw = {**BASE, "data_dir_separate": False}
    assert judged_local_index_claim(**kw) == \
        "refuse_data_dir_inside_source"
    kw = {**BASE, "namespace_bound": False}
    assert judged_local_index_claim(**kw) == \
        "refuse_namespace_unbound"


def test_remote_or_unconsented_embedder_refuses():
    kw = {**BASE, "embedder": "remote"}
    assert judged_local_index_claim(**kw) == "refuse_remote_embedder"
    kw = {**BASE, "embedder": "neural_local"}
    assert judged_local_index_claim(**kw) == \
        "refuse_embedder_download_unconsented"
    assert local_index_may_claim(**kw) is False


def test_insecure_never_wears_clean_claim():
    kw = {**BASE, "auth_disabled": True, "loopback_only": False}
    assert judged_local_index_claim(**kw) == "refuse_insecure_exposed"
    kw = {**BASE, "auth_disabled": True}
    assert judged_local_index_claim(**kw) == \
        "indexed_local_insecure_loopback"
    assert local_index_may_claim(**kw) is False


def test_garbage_never_claims_indexed():
    for field, bad in (("embedder", "cloud"), ("embedder", None),
                       ("source", "curl_sh"), ("source", 1)):
        assert judged_local_index_claim(
            **{**BASE, field: bad}) is None
        assert local_index_may_claim(
            **{**BASE, field: bad}) is False
    for field in ("owner_scoped", "data_dir_separate",
                  "namespace_bound", "embedder_download_consented",
                  "auth_disabled", "loopback_only"):
        for bad in ("true", 1, None):
            assert judged_local_index_claim(
                **{**BASE, field: bad}) is None
