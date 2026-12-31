"""Invite check b 2026-12-27: activation residual faces.

First batch judged stored hash/expiry/attempts and bare-consume;
a2a invite links were token-check-c.  This guards what remained:
suspended/garbage-status accounts activating with a live code,
one-time-code helpers str()-ifying garbage, stored account rows
crashing/riding reprs, and invite creation reporting success
when the account never persisted.
"""
from __future__ import annotations

import threading

import pytest

from src.kernels.identity import IdentityManager
from src.kernels.identity import _accounts as A

SECRET = "SECRETXYZ"


def _bare(nodes):
    m = object.__new__(IdentityManager)
    m._lock = threading.RLock()
    m._accounts = nodes
    m._identities = {}
    m._principal_index = {}
    m._persist_account = lambda n: True
    m._account_audit = lambda **k: None
    m._audit_denial = lambda **k: None
    return m


def _node(p, **kw):
    base = dict(principal=p, parent_id="root", depth=1, root_id="root",
                permissions=frozenset(), status=A.ACCOUNT_STATUS_PENDING)
    base.update(kw)
    return A.AccountNode(**base)


def _invited(p="mem", code="AC-TEST-CODE", **kw):
    kw.setdefault("activation_hash", A.hash_code(code))
    kw.setdefault("activation_expires_at", A.expires_at())
    return _node(p, **kw)


def _root():
    return _node("root", parent_id=None, depth=0,
                 status=A.ACCOUNT_STATUS_ACTIVE,
                 permissions=frozenset({A.SCOPE_MANAGE_CHILDREN}))


def test_suspended_or_garbage_status_cannot_activate():
    # A live code must not unsuspend an account, and a tampered
    # status must not read as activatable.  Pending (invited,
    # awaiting activation) and active (fresh member default)
    # remain the activatable states.
    for status in (A.ACCOUNT_STATUS_SUSPENDED, A.ACCOUNT_STATUS_DELETED,
                   "banana", [SECRET], None, True):
        A.limiter.reset("activate:mem")
        m = _bare({"mem": _invited(status=status)})
        with pytest.raises(A.AccountError):
            m.verify_activation_code("mem", "AC-TEST-CODE")
        with pytest.raises(A.AccountError):
            m.consume_activation_code("mem")
        assert m._accounts["mem"].status == status
        assert m._accounts["mem"].activation_hash != ""
    for status in (A.ACCOUNT_STATUS_PENDING, A.ACCOUNT_STATUS_ACTIVE):
        A.limiter.reset("activate:mem")
        m = _bare({"mem": _invited(status=status)})
        assert m.verify_activation_code("mem", "AC-TEST-CODE")
        assert m.consume_activation_code("mem").status == \
            A.ACCOUNT_STATUS_ACTIVE


def test_one_time_code_helpers_judge_garbage():
    # Container/huge prefix must not ride its repr into the code
    # handed to the invitee; internal prefixes keep working.
    for prefix in ([SECRET], {"k": SECRET}, "x" * 100000, "", None, 123,
                   "ac", "A C", "AC-"):
        code = A.generate_code(prefix)
        assert SECRET not in code and len(code) < 64
    assert A.generate_code("AC").startswith("AC-")
    assert A.generate_code("RC").startswith("RC-")
    # Garbage code/key never hashes a repr or the empty string,
    # and a container key must not crash.
    for code, key in (([SECRET], ""), ({"k": SECRET}, ""), (None, ""),
                      ("", ""), ("x" * 100000, ""), ("AC-X", [SECRET]),
                      ("AC-X", 123)):
        assert A.hash_code(code, key) == ""
    assert A.hash_code("AC-X").startswith("sha256:")
    assert A.code_matches("AC-X", A.hash_code("AC-X")) is True
    assert A.code_matches([SECRET], A.hash_code("AC-X")) is False


def test_stored_account_row_garbage_cleaned_no_crash():
    rec = {"principal": "mem", "parent_id": "root", "root_id": "root",
           "status": A.ACCOUNT_STATUS_PENDING,
           "depth": float("inf"), "security_epoch": float("nan"),
           "recovery_hash": [SECRET], "key_auth_source": [SECRET],
           "created_at": [SECRET], "updated_at": {"k": SECRET},
           "source": "x" * 100000}
    n = A.AccountNode.from_record(rec)  # must not raise OverflowError
    assert SECRET not in repr(n.to_record())
    assert n.recovery_hash == ""
    assert isinstance(n.depth, int) and 0 <= n.depth <= 64
    assert isinstance(n.security_epoch, int) and n.security_epoch >= 0
    assert len(n.source) <= 64 and len(n.created_at) <= 64
    rec.update(depth=True, security_epoch=-5, recovery_hash="banana",
               key_auth_source="x" * 100000, created_at="x" * 100000,
               updated_at="2026-01-01T00:00:00", source="runtime")
    n = A.AccountNode.from_record(rec)
    assert n.depth == 0 and n.security_epoch == 0
    assert n.recovery_hash == "" and len(n.key_auth_source) <= 64
    # A real recovery hash survives the round trip.
    rec.update(depth=1, security_epoch=3,
               recovery_hash=A.hash_code("RC-X"))
    n = A.AccountNode.from_record(rec)
    assert n.recovery_hash == A.hash_code("RC-X")
    assert n.depth == 1 and n.security_epoch == 3


def test_tampered_node_to_record_never_crashes_or_rides():
    n = _node("mem", depth=[SECRET], security_epoch="3",
              permissions="account:read", activation_attempts=[SECRET],
              activation_hash=[SECRET], recovery_hash=[SECRET],
              status=[SECRET], created_at=[SECRET], source=[SECRET],
              key_auth_source=[SECRET])
    record = n.to_record()  # must not raise TypeError
    assert SECRET not in repr(record)
    # Bare-string permissions never character-split into grants.
    assert record["permissions"] == []
    assert record["activation_hash"] == ""
    assert record["recovery_hash"] == ""
    assert record["status"] == A.ACCOUNT_STATUS_SUSPENDED


def test_grant_decision_garbage_denied_no_crash():
    nodes = {"root": _root()}
    for grant in (None, 123, {"account:read": 1}, "account:read",
                  [{"x": SECRET}], [None], [True]):
        decision, _code = A.grant_decision(nodes, "root", "mem", grant)
        assert decision == "deny", grant
        decision, _code = A.revoke_decision(nodes, "root", "mem", grant)
        assert decision == "deny", grant
    assert A.grant_decision(nodes, "root", "mem",
                            ["account:read"])[0] == "allow"


def test_invite_persist_failure_is_not_fake_success():
    # Member invite: account row never persisted -> no activation
    # code handed out, no half-account left in memory.
    m = _bare({"root": _root()})
    m._identity_has_scope = lambda p, s: True
    m.get_identity_by_principal = lambda p: None
    m.create_member_identity = lambda **k: object()
    m._identity_registered_at = lambda p: "2026-01-01T00:00:00"
    m._store_account = lambda n: False
    with pytest.raises(A.AccountError):
        m.create_member_account("root", "mem")
    assert "mem" not in m._accounts

    # Re-issue: persist failure -> code not returned, old row kept.
    m = _bare({"root": _root(), "mem": _node("mem")})
    m._persist_account = lambda n: False
    with pytest.raises(A.AccountError):
        m.issue_activation_code("root", "mem")
    assert m._accounts["mem"].activation_hash == ""

    # Consume: persist failure -> not activated, code not spent.
    m = _bare({"mem": _invited()})
    m._persist_account = lambda n: False
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")
    assert m._accounts["mem"].status == A.ACCOUNT_STATUS_PENDING
    assert m._accounts["mem"].activation_hash != ""
