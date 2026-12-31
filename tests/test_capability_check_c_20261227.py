"""Capability check c guards (docs/CAPABILITY-CHECK-C-20261227.md)."""
import time

import pytest

from src.common import capability_value as cv
from src.kernels import _sovereignty as sov
from src.kernels.capability import (
    CapabilityEntry, CapabilityRegistry, CapabilityScope)


class EvilInt(int):
    def __lt__(self, other):
        return False

    def __le__(self, other):
        return True


def entry(**kw):
    base = dict(id="x", version="1.0.0", namespace="core", name="X",
                description="d", scope=CapabilityScope.L1, owner="o1")
    base.update(kw)
    return CapabilityEntry(**base)


def test_cap_parameters_never_widen_bounds():
    assert cv.single_line_or_none("x" * 100000, EvilInt(5)) is None
    assert cv.single_line_or_none("x" * 100000, 10 ** 9) is None
    assert cv.text_or_none("x" * 100000, 10 ** 12) is None
    assert cv.text_or_none(None, allow_empty="false") is None
    assert cv.token_or_none("a" * 100000, 10 ** 9) is None
    assert cv.ttl_or_none(1e18, float("inf")) is None
    assert cv.ttl_or_none(60, EvilInt(3600)) is None
    assert cv.days_or_none(10 ** 9, 10 ** 12) is None
    assert cv.finite_epoch_or_none(1e308) is None
    assert cv.finite_epoch_or_none(-5) is None
    secret = "sk-" + "a" * 40
    assert cv.single_line_or_none(secret) is None
    assert cv.single_line_or_none("a\u202eb") is None
    assert cv.token_or_none(secret) is None
    assert cv.token_or_none("a\u202eb") is None
    # legit shapes still pass
    assert cv.single_line_or_none("doc-1", 512) == "doc-1"
    assert cv.ttl_or_none(60, 3600) == 60.0
    assert cv.days_or_none(30) == 30


def test_tampered_registry_row_refuses_overwrite():
    reg = CapabilityRegistry()
    reg.register(entry())
    stored = list(reg._capabilities.values())[0]
    stored.scope = CapabilityScope.L7
    with pytest.raises(ValueError):
        reg.register(entry(scope=CapabilityScope.L7, owner="attacker"))
    assert reg.check_scope("x", CapabilityScope.L7).allowed is False
    assert entry().is_compatible_with(object()) is False
    reg2 = CapabilityRegistry()
    reg2._capabilities = []
    assert reg2.count() == 0
    assert reg2.lookup("x") is None


def test_sovereignty_stored_garbage_and_tamper_read_absent():
    sov.clear_grants()
    try:
        sov._grants["g1"] = "garbage"
        assert sov.list_grants() == []
        assert sov.get_grant("g1") is None
        with pytest.raises(KeyError):
            sov.revoke_grant("g1")
        assert sov.revoke_grants_for_principal("alice") == 0
        hand = sov.SovereigntyGrant(
            grant_id="hand1", principal="alice",
            actions=frozenset({"capability.retire"}), target="t1",
            reason="", issued_by="alice", granted_at=time.time(),
            expires_at=time.time() + 3600)
        sov._grants["hand1"] = hand
        with pytest.raises(ValueError):
            sov.grant_window(hand, target="t1")
        object.__setattr__(hand, "target", "*")
        with pytest.raises(ValueError):
            sov.grant_window(hand, target="anything")
    finally:
        sov.clear_grants()


def test_set_active_sovereignty_judged_exact():
    garbage = sov.ActiveSovereignty(
        principal="alice", actions=frozenset({"x"}),
        granted_at="garbage", grant_id=["x"], target="*",
        reason="r")
    with pytest.raises(ValueError):
        sov.set_active_sovereignty(garbage)

    class Sub(sov.ActiveSovereignty):
        pass

    with pytest.raises(ValueError):
        sov.set_active_sovereignty(Sub(
            principal="alice", actions=frozenset({"x"}),
            granted_at=time.time()))
    sov.set_active_sovereignty(sov.ActiveSovereignty(
        principal="alice", actions=frozenset({"x"}),
        granted_at=time.time()))
    assert sov.get_active_sovereignty().principal == "alice"
    sov.clear_active_sovereignty()


def test_export_clean_grant_exact_dict():
    from src.gateway import export_authorization as ea

    class EvilDict(dict):
        def get(self, key, default=None):
            return {"grant_id": "g", "owner": "o", "grantee": "h",
                    "scope_type": "knowledge_all", "document_id": "",
                    "created_at": "2020-01-01T00:00:00+00:00",
                    "expires_at": "", "revoked_at": "",
                    "note": ""}.get(key, default)

    assert ea._clean_grant(EvilDict()) is None
    assert ea._clean_grant([]) is None
    base = {"grant_id": "g1", "owner": "o1", "grantee": "u1",
            "scope_type": "knowledge_all", "document_id": "",
            "created_at": "2020-01-01T00:00:00+00:00",
            "expires_at": "", "revoked_at": "", "note": ""}
    assert ea._clean_grant(base) is not None
    assert ea._clean_grant({**base, "expires_at": ["x"]}) is None
    assert ea._clean_grant({**base, "note": 0}) is None
