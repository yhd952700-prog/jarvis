"""Expiry-check-g guards: create faces cap their TTL, but stored
far-future expiry rows read live forever (recovery fallback 1h,
export grant 3650d, sovereignty grant 1h, feature cache 10y,
skill always-approval 90d, prompt cache 10y)."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

NOW = datetime.now(timezone.utc)
FAR = (NOW + timedelta(days=36500)).isoformat()


def test_recovery_fallback_far_future_expired():
    from src.gateway.recovery_handoff import _expired

    # Fresh clock: module-level NOW can be >10min old by the time a
    # loaded CI shard reaches this test, expiring the legit window.
    now = datetime.now(timezone.utc)

    assert _expired(FAR) is True
    assert _expired("garbage") is True
    assert _expired((now - timedelta(hours=1)).isoformat()) is True
    # Legit fallback window (<=1h ahead) stays live.
    assert _expired((now + timedelta(minutes=10)).isoformat()) is False
    assert _expired((now + timedelta(minutes=59)).isoformat()) is False


def test_export_grant_far_future_inactive():
    from src.gateway.export_authorization import _clean_grant, _is_active

    grant = {"scope_type": "knowledge_all", "revoked_at": "",
             "created_at": NOW.isoformat(), "expires_at": FAR}
    assert _is_active(grant) is False
    raw = {"grant_id": "g1", "owner": "alice", "grantee": "bob",
           "scope_type": "knowledge_all", "document_id": "",
           "created_at": NOW.isoformat(), "expires_at": FAR,
           "revoked_at": "", "note": ""}
    assert _clean_grant(raw) is None
    # Legit: empty expiry is the permanent contract; 3650d cap edge live.
    assert _is_active({**grant, "expires_at": ""}) is True
    edge = (NOW + timedelta(days=3650)).isoformat()
    assert _is_active({**grant, "expires_at": edge}) is True
    assert _clean_grant({**raw, "expires_at": edge}) is not None


def test_sovereignty_grant_far_future_refused():
    import pytest

    from src.kernels._sovereignty import SovereigntyGrant

    base = dict(grant_id="g1", principal="alice",
                actions=frozenset({"capability.retire"}),
                target="prod", reason="", issued_by="alice",
                granted_at=time.time())
    with pytest.raises(ValueError):
        SovereigntyGrant(**base, expires_at=time.time() + 36500 * 86400)
    grant = SovereigntyGrant(**base, expires_at=time.time() + 1800)
    assert grant.is_active() is True
    # Tampered after construction: stretched expiry reads expired.
    object.__setattr__(grant, "expires_at", time.time() + 36500 * 86400)
    assert grant.is_expired() is True
    assert grant.is_active() is False
    assert grant.remaining_seconds() == 0.0


def test_feature_cache_far_future_expired():
    from src.mlops.feature_store import FeatureStore, FeatureValue

    store = FeatureStore()
    store._online_store["e1:f1"] = FeatureValue(
        feature_name="f1", entity_key="e1", value=42, expires_at=FAR)
    assert store.get_feature(
        "f1", "e1", compute_if_missing=False) is None
    store._online_store["e1:f1"] = FeatureValue(
        feature_name="f1", entity_key="e1", value=43, expires_at=FAR)
    assert store.get_offline_features(["f1"], ["e1"]) == {"e1": {"f1": None}}
    # Legit near expiry and no-expiry (ttl=0 contract) stay live.
    near = (NOW + timedelta(hours=1)).isoformat()
    store._online_store["e1:f1"] = FeatureValue(
        feature_name="f1", entity_key="e1", value=44, expires_at=near)
    got = store.get_feature("f1", "e1", compute_if_missing=False)
    assert got is not None and got.value == 44
    store._online_store["e1:f1"] = FeatureValue(
        feature_name="f1", entity_key="e1", value=45, expires_at=None)
    got = store.get_feature("f1", "e1", compute_if_missing=False)
    assert got is not None and got.value == 45


def test_skill_always_approval_empty_or_far_expiry_dead():
    from src.gateway.skill_runtime import SkillApprovalStore

    store = SkillApprovalStore.__new__(SkillApprovalStore)
    key = store._key("s1", "main", "hash1", "sha1")
    for exp in ("", None, FAR, "garbage"):
        row = {**key, "status": "approved", "mode": "always",
               "uses_remaining": -1, "expires_at": exp}
        assert store._match(row, key) is False, exp
    near = (NOW + timedelta(days=30)).isoformat().replace("+00:00", "Z")
    row = {**key, "status": "approved", "mode": "always",
           "uses_remaining": -1, "expires_at": near}
    assert store._match(row, key) is True
    # Once approval carries no expiry by contract; pending neither.
    once = {**key, "status": "approved", "mode": "once",
            "uses_remaining": 1, "expires_at": ""}
    assert store._match(once, key) is True
    pending = {**key, "status": "pending", "mode": "",
               "uses_remaining": 0, "expires_at": ""}
    assert store._match(pending, key, approved_only=False,
                        require_uses=False) is True
    # Garbage uses_remaining must not crash the claim path.
    bad = {**key, "status": "approved", "mode": "always",
           "uses_remaining": "x", "expires_at": near}
    assert store._match(bad, key) is False


def test_prompt_cache_evil_and_far_expiry_expired():
    from src.model_gateway.prompt_cache import PromptCacheEntry

    class EvilFloat(float):
        def __eq__(self, other):
            return True

        def __hash__(self):
            return 0

    past = PromptCacheEntry(key="k", value=1,
                            expires_at=EvilFloat(time.time() - 100))
    assert past.is_expired() is True
    far = PromptCacheEntry(key="k", value=1,
                           expires_at=time.time() + 36500 * 86400)
    assert far.is_expired() is True
    assert PromptCacheEntry(key="k", value=1,
                            expires_at="garbage").is_expired() is True
    # Legit: 0 = no expiry contract; near future live; past expired.
    assert PromptCacheEntry(key="k", value=1,
                            expires_at=0.0).is_expired() is False
    assert PromptCacheEntry(
        key="k", value=1,
        expires_at=time.time() + 3600).is_expired() is False
    assert PromptCacheEntry(
        key="k", value=1,
        expires_at=time.time() - 5).is_expired() is True
