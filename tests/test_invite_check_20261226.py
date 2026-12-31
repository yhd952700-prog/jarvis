"""Invite check 2026-12-26: member invite + activation code lifecycle.

a2a invite links were covered by token-check-c; this guards the
owner-invites-member activation surface (kernels/identity).
"""
from __future__ import annotations

import threading

import pytest

from src.kernels.identity import IdentityManager
from src.kernels.identity import _accounts as A


def _bare(nodes):
    m = object.__new__(IdentityManager)
    m._lock = threading.RLock()
    m._accounts = nodes
    m._persist_account = lambda n: True  # real contract returns bool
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


def test_consume_requires_live_code():
    # No hash / deleted / expired must never activate.
    for n in (_node("m1"),
              _invited("m2", status=A.ACCOUNT_STATUS_DELETED),
              _invited("m3", activation_expires_at="2020-01-01T00:00:00")):
        m = _bare({n.principal: n})
        with pytest.raises(A.AccountError):
            m.consume_activation_code(n.principal)
        assert m._accounts[n.principal].status != A.ACCOUNT_STATUS_ACTIVE
    # Verified live code still consumes exactly once.
    m = _bare({"mem": _invited()})
    assert m.verify_activation_code("mem", "AC-TEST-CODE").principal == "mem"
    out = m.consume_activation_code("mem")
    assert out.status == A.ACCOUNT_STATUS_ACTIVE and out.activation_hash == ""
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")


def test_verify_attempts_garbage_fail_closed_no_crash():
    for attempts in ("3", True, -100, 2.9, None, ["x"]):
        m = _bare({"mem": _invited(activation_attempts=attempts)})
        with pytest.raises(A.AccountError):
            m.verify_activation_code("mem", "AC-TEST-CODE")


def test_issue_normalizes_target():
    root = _node("root", parent_id=None, depth=0,
                 status=A.ACCOUNT_STATUS_ACTIVE,
                 permissions=frozenset({A.SCOPE_MANAGE_CHILDREN}))
    m = _bare({"root": root, "mem": _node("mem")})
    code, stamp = m.issue_activation_code("root", " human:mem ")
    assert code.startswith("AC-") and stamp
    assert m._accounts["mem"].activation_hash.startswith("sha256:")
    assert m.verify_activation_code("mem", code).principal == "mem"
    with pytest.raises(A.AccountError):
        m.issue_activation_code("root", ["mem"])


def test_from_record_activation_shapes_cleaned():
    rec = {"principal": "mem", "parent_id": "root", "root_id": "root",
           "status": A.ACCOUNT_STATUS_PENDING,
           "activation_hash": ["sha256:abc"],
           "activation_expires_at": ["2999-01-01"],
           "activation_attempts": -100}
    n = A.AccountNode.from_record(rec)
    assert n.activation_hash == ""
    assert n.activation_expires_at is None
    assert n.activation_attempts == A.MAX_ACTIVATION_ATTEMPTS
    rec.update(activation_hash=A.hash_code("AC-X"),
               activation_expires_at=A.expires_at(),
               activation_attempts=2)
    n = A.AccountNode.from_record(rec)
    assert n.activation_hash == A.hash_code("AC-X")
    assert n.activation_attempts == 2
