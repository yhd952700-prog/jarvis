"""过期判定第二批：cache/budget 等登记残留面 fail-closed。

NaN/inf 过期值永不过期、aware/naive 相减崩、畸形 float() 崩，
都是第一批登记的残留类。本测钉第二批接入面。
"""
import json
import math
import time
from datetime import datetime, timedelta, timezone

import pytest


def test_budget_active_releases_aware_no_crash():
    from src.ai.budget import _active_releases

    future_aware = (datetime.now(timezone.utc)
                    + timedelta(hours=1)).isoformat()
    past_aware = (datetime.now(timezone.utc)
                  - timedelta(hours=1)).isoformat()
    future_naive = (datetime.now() + timedelta(hours=1)).isoformat()
    out = _active_releases([
        {"expires_at": future_aware, "id": "a"},
        {"expires_at": past_aware, "id": "b"},
        {"expires_at": future_naive, "id": "c"},
        {"expires_at": "junk", "id": "d"},
        {"expires_at": None, "id": "e"},
    ])
    assert [r["id"] for r in out] == ["a", "c"]


def test_context_store_malformed_expiry(tmp_path):
    from src.ai.context_compression import SpaceOriginalStore

    store = SpaceOriginalStore(base=tmp_path)
    token = store.put("space1", "hello world")
    # 篡改落盘过期为 NaN / 畸形：不得永不过期、不得崩
    path = store._path("space1", token)
    data = json.loads(path.read_text(encoding="utf-8"))
    for bad in (math.nan, math.inf, "junk"):
        data["expires_at"] = bad
        path.write_text(json.dumps(data), encoding="utf-8")
        assert store.get("space1", token) is None, bad
        path.write_text(json.dumps(data), encoding="utf-8")
    store._evict("space1")  # 畸形 created/expires 不崩
    data["created_at"] = "junk"
    data["expires_at"] = time.time() + 3600
    path.write_text(json.dumps(data), encoding="utf-8")
    store._evict("space1")


def test_tus_malformed_expiry():
    from fastapi import HTTPException

    from src.gateway.tus_uploads import _check_not_expired

    for bad in (math.nan, math.inf, "junk", None):
        with pytest.raises(HTTPException) as exc:
            _check_not_expired({"id": "nope-" + str(bad), "expires_at": bad})
        assert exc.value.status_code == 410, bad
    _check_not_expired({"id": "ok", "expires_at": time.time() + 3600})


def test_cache_ttl_finite_and_disk_malformed(tmp_path):
    from src.performance.cache import DiskCache, LRUCache
    from src.performance.cache_models import CacheEntry

    # Construct-time garbage is rejected (cache-check); a
    # post-construct tampered expiry must still read expired.
    with pytest.raises(ValueError):
        CacheEntry(key="k", value=1, created_at=0, accessed_at=0,
                   expiry=math.nan)
    entry = CacheEntry(key="k", value=1, created_at=0, accessed_at=0,
                       expiry=None)
    entry.expiry = math.nan
    assert entry.is_expired() is True
    entry.expiry = math.inf
    assert entry.is_expired() is True
    entry.expiry = None
    assert entry.is_expired() is False

    mem = LRUCache()
    for bad_ttl in (math.nan, math.inf, -math.inf, True):
        with pytest.raises(ValueError):
            mem.put("k", 1, ttl=bad_ttl)

    disk = DiskCache(str(tmp_path))
    with pytest.raises(ValueError):
        disk.put("k", 1, ttl=math.inf)
    disk.put("k", {"v": 1}, ttl=3600)
    path = disk._path("k")
    data = json.loads(open(path, encoding="utf-8").read())
    for bad in (math.nan, math.inf, "junk"):
        data["expiry"] = bad
        open(path, "w", encoding="utf-8").write(json.dumps(data))
        assert disk.get("k") is None, bad
        open(path, "w", encoding="utf-8").write(json.dumps(data))
        assert disk.contains("k") is False, bad
        open(path, "w", encoding="utf-8").write(json.dumps(data))
        assert disk.ttl("k") == 0, bad
        open(path, "w", encoding="utf-8").write(json.dumps(data))
        assert disk.cleanup() == 1, bad


def test_storage_entry_and_memory_backend_nan():
    from src.storage.backends import StorageInMemoryBackend, StorageEntry

    entry = StorageEntry(key="k", value=1, created_at=time.time(),
                         updated_at=time.time(), ttl=math.nan)
    assert entry.is_expired() is True
    entry.ttl = math.inf
    assert entry.is_expired() is True
    entry.ttl = None
    assert entry.is_expired() is False

    backend = StorageInMemoryBackend()
    with pytest.raises(ValueError):
        backend.put("k", 1, ttl=math.nan)
    backend.put("k", 1, ttl=3600)
    backend._entries["k"].expiry = math.nan
    assert backend.contains("k") is False
    assert backend.cleanup() == 1


def test_a2a_invite_naive_expiry_invalid(monkeypatch):
    from src.gateway import a2a

    invite = {"used": False, "expires_at": "2999-01-01T00:00:00",
              "principal": "p", "role": "viewer"}
    monkeypatch.setattr(a2a, "load_state", lambda: {"invites": {}})
    monkeypatch.setattr(a2a, "_find_invite", lambda state, token: invite)
    assert a2a.invite_status("t")["state"] == "invalid"
    from datetime import datetime, timedelta, timezone
    invite["expires_at"] = (datetime.now(timezone.utc)
                            + timedelta(days=1)).astimezone(
                                timezone(timedelta(hours=8))).isoformat()
    assert a2a.invite_status("t")["state"] == "valid"


def test_scheduler_host_aware_expiry_no_crash():
    from src.tasks import scheduler_host

    class FakeScheduler:
        def host_lease_status(self):
            return {"held_by_self": False, "owner": "other",
                    "expires_at": (datetime.now(timezone.utc)
                                   + timedelta(hours=1)).isoformat()}

    msg = scheduler_host.host_lease_busy_reason(FakeScheduler())
    assert msg and "另一个宿主" in msg


def test_knowledge_expiry_state_aware_no_crash():
    from src.ai.knowledge.service import expiry_state

    future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
    state, days = expiry_state(future, 7)
    assert state == "ok" and days >= 29
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    assert expiry_state(past, 7)[0] == "expired"


def test_consent_and_baa_nan_expired():
    from src.compliance.gdpr import ConsentManager, ConsentRecord, ConsentStatus
    from src.compliance.hipaa import BaaManager, BaaStatus, BusinessAssociateAgreement

    cm = ConsentManager()
    cm._consents["u"] = [ConsentRecord(
        consent_id="c1", user_id="u", purpose="p", status=ConsentStatus.GRANTED,
        granted_at=time.time(), expires_at=math.nan)]
    assert cm.has_consent("u", "p") is False
    assert cm.get_active_consents("u") == []
    assert len(cm.get_expired_consents()) == 1

    hm = BaaManager()
    hm._baas["b"] = BusinessAssociateAgreement(
        baa_id="b", entity_name="E", entity_type="vendor", status=BaaStatus.SIGNED,
        effective_date=time.time() - 10, expiration_date=math.inf)
    assert hm.has_baa("E") is False
    assert hm.get_active_baas() == []


def test_coordination_ttl_inf_rejected(tmp_path):
    from src.distribution.coordination import FileLockLease

    lease = FileLockLease("expiry-sweep2", directory=str(tmp_path))
    with pytest.raises(ValueError):
        lease.acquire("owner", ttl_sec=math.inf)
    with pytest.raises(ValueError):
        lease.acquire("owner", ttl_sec=math.nan)
    ok, token = lease.acquire("owner", ttl_sec=60)
    assert ok and lease.validate("owner", token)
    assert lease.renew("owner", token, ttl_sec=math.inf) is None


def test_bundle_and_grant_and_trust_expiry():
    from src.kernels._sovereignty import SovereigntyGrant
    from src.kernels.trust import TrustScore
    from src.model_hub.oauth import bundle_expired

    assert bundle_expired({"expires_at": math.nan}) is True
    assert bundle_expired({"expires_at": math.inf}) is True
    assert bundle_expired({}) is False
    assert bundle_expired({"expires_at": time.time() + 3600}) is False

    grant = SovereigntyGrant.__new__(SovereigntyGrant)
    object.__setattr__(grant, "expires_at", math.inf)
    object.__setattr__(grant, "revoked_at", None)
    assert grant.is_expired() is True

    score = TrustScore.__new__(TrustScore)
    object.__setattr__(score, "valid_until", datetime.now(timezone.utc) + timedelta(hours=1))
    assert score.is_expired is False
    object.__setattr__(score, "valid_until", datetime.now(timezone.utc) - timedelta(hours=1))
    assert score.is_expired is True


def test_prompt_cache_nan():
    from src.model_gateway.prompt_cache import PromptCacheEntry as PromptEntry

    entry = PromptEntry(key="k", value=1, expires_at=math.nan)
    assert entry.is_expired() is True
    entry.expires_at = 0.0
    assert entry.is_expired() is False
