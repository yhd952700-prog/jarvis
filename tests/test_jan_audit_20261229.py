from src.common.localmodel_value import (
    judged_offline_session,
    session_may_claim_offline,
)

BASE = dict(provider="local", model_downloaded=True,
            remote_mcp=False, api_loopback_only=True)


def test_truly_local_session_may_claim_offline():
    assert judged_offline_session(**BASE) == "offline_local"
    assert session_may_claim_offline(**BASE) is True


def test_cloud_or_remote_mcp_is_never_offline():
    # Jan-style cloud integration / remote MCP is egress; the
    # session must never wear the "100% offline" label.
    kw = {**BASE, "provider": "cloud"}
    assert judged_offline_session(**kw) == "refuse_cloud_provider"
    assert session_may_claim_offline(**kw) is False
    kw = {**BASE, "remote_mcp": True}
    assert judged_offline_session(**kw) == "refuse_remote_mcp"
    assert session_may_claim_offline(**kw) is False


def test_undownloaded_model_and_exposed_api_refuse():
    kw = {**BASE, "model_downloaded": False}
    assert judged_offline_session(**kw) == "refuse_model_not_local"
    kw = {**BASE, "api_loopback_only": False}
    assert judged_offline_session(**kw) == "refuse_api_exposed"
    assert session_may_claim_offline(**kw) is False


def test_garbage_never_claims_offline():
    for bad in ("LOCAL", "hybrid", "", None, 1, True):
        assert judged_offline_session(
            **{**BASE, "provider": bad}) is None
        assert session_may_claim_offline(
            **{**BASE, "provider": bad}) is False
    for field in ("model_downloaded", "remote_mcp",
                  "api_loopback_only"):
        for bad in ("true", 1, None):
            assert judged_offline_session(
                **{**BASE, field: bad}) is None
