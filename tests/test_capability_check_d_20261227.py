import sys, time
sys.path.insert(0, ".")
from datetime import datetime, timezone, timedelta
import pytest
from src.common import capability_value as cv
from src.kernels.capability import (CapabilityEntry, CapabilityRegistry,
    CapabilityScope, CapabilityStatus)
from src.kernels._sovereignty import (SovereigntyGrant, ActiveSovereignty,
    set_active_sovereignty, clear_active_sovereignty)

SECRET = "sk-" + "A" * 40

def mk(**kw):
    d = dict(id="cap1", version="1.0.0", namespace="core", name="Cap",
             description="d", scope=CapabilityScope.L3, owner="own")
    d.update(kw); return CapabilityEntry(**d)

def test_invisible_identity_text_refused():
    for bad in ("a\u2028b", "a\u2029b", "adm\u034fin", "adm\ufe0fin"):
        assert cv.single_line_or_none(bad) is None
        assert cv.token_or_none(bad) is None
    assert cv.single_line_or_none("plain target") == "plain target"

def test_audit_text_refuses_secret_bidi():
    assert cv.audit_text_or_none("reason " + SECRET) is None
    assert cv.audit_text_or_none("a\u202eb") is None
    assert cv.audit_text_or_none("a\u2028b") is None
    assert cv.audit_text_or_none("line1\nline2 ok") == "line1\nline2 ok"
    assert cv.description_text_or_none("desc " + SECRET) is None
    assert cv.metadata_or_none({"note": "a\u202eb"}) is None
    assert cv.metadata_or_none({"note": "plain"}) == {"note": "plain"}
    # raw text stays raw for owner content (diff text)
    assert cv.text_or_none("diff " + SECRET) is not None

def test_registry_name_description_dates():
    for kw in (dict(name=SECRET), dict(name="a\u202eb"),
               dict(name="a\nb"), dict(description=SECRET),
               dict(description="a\u202eb"),
               dict(created_at=datetime.now(timezone.utc)
                    + timedelta(days=365)),
               dict(deprecated_at=datetime.now(timezone.utc))):
        with pytest.raises(ValueError):
            mk(**kw)
    e = mk(status=CapabilityStatus.DEPRECATED,
           deprecated_at=datetime.now(timezone.utc))
    assert e.status is CapabilityStatus.DEPRECATED

def test_registry_seal_covers_metadata_and_dates():
    r = CapabilityRegistry(); r.register(mk())
    key = "core.cap1@v1.0.0"
    r._capabilities[key].metadata = {"note": "tampered"}
    assert r.lookup("cap1", "core") is None
    r2 = CapabilityRegistry(); r2.register(mk())
    r2._capabilities[key].created_at = (
        datetime.now(timezone.utc) - timedelta(days=1))
    assert r2.lookup("cap1", "core") is None
    r3 = CapabilityRegistry(); r3.register(mk())
    r3._capabilities["junk"] = object()
    assert r3.count() == 1 and r3.count_active() == 1

def test_deprecate_alias_tamper_no_half_apply():
    r = CapabilityRegistry(); r.register(mk()); r.register(mk(id="cap2"))
    r._deprecated_aliases = []
    assert r.deprecate("cap1", "core", "cap2", "core") is False
    assert r.lookup("cap1", "core").status is CapabilityStatus.ACTIVE
    r._deprecated_aliases = {}
    assert r.deprecate("cap1", "core", "cap2", "core") is True
    assert r.resolve_deprecated("core.cap1@v1.0.0") == "core.cap2@v1.0.0"

def test_sovereignty_reason_and_times():
    now = time.time()
    def grant(**kw):
        d = dict(grant_id="g1", principal="alice", actions={"read"},
                 target="doc1", reason="ok", issued_by="bob",
                 granted_at=now - 10, expires_at=now + 3600)
        d.update(kw); return SovereigntyGrant(**d)
    for kw in (dict(reason=SECRET), dict(reason="a\u202eb"),
               dict(revoked_at=now - 100),
               dict(revoke_reason="bad"),
               dict(granted_at=now + 86400, expires_at=now + 90000)):
        with pytest.raises(ValueError):
            grant(**kw)
    assert grant(revoked_at=now, revoke_reason="done").is_revoked
    with pytest.raises(ValueError):
        set_active_sovereignty(ActiveSovereignty(
            principal="alice", actions={"read"},
            granted_at=now + 86400, reason="ok"))
    with pytest.raises(ValueError):
        set_active_sovereignty(ActiveSovereignty(
            principal="alice", actions={"read"},
            granted_at=now, reason=SECRET))
    clear_active_sovereignty()
