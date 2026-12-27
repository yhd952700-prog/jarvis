"""Activation check 2026-12-27: residual activation faces.

Invite a/b/c judged activation-code shapes, status gates, invite
links and the limiter; plugin a-d judged registry/list shapes.
This guards what remained, probe-proved before fixing:

- verify/consume were unbound: a bare consume activated, and a
  code reissued between verify and consume was spent unverified.
- a fresh code could be issued to a suspended account and used
  after unsuspend without reissue.
- resolve_role ran evil str-subclass hooks and echoed secrets.
- the gateway plugin activate gate read activatable="false" as
  activatable, echoed an unbounded plugin_id in its 404, and
  reported a None activation result as an empty success.
- the translate activation endpoint rode container/secret result
  fields, NaN confidence and raw ValueError text to the caller.
"""
from __future__ import annotations

import threading

import pytest
from fastapi import HTTPException

from src.kernels.identity import IdentityManager
from src.kernels.identity import _accounts as A
from src.kernels.plugin import PluginStatus
import src.gateway.plugins as P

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


def _invited(p="mem", code="AC-OLD", **kw):
    kw.setdefault("activation_hash", A.hash_code(code))
    kw.setdefault("activation_expires_at", A.expires_at())
    return _node(p, **kw)


def _root():
    return _node("root", parent_id=None, depth=0,
                 status=A.ACCOUNT_STATUS_ACTIVE,
                 permissions=frozenset({A.SCOPE_MANAGE_CHILDREN}))


def test_consume_is_bound_to_the_verified_code():
    # Bare consume (never verified) must not activate.
    A.limiter.reset("activate:mem")
    m = _bare({"mem": _invited()})
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")
    assert m._accounts["mem"].status == A.ACCOUNT_STATUS_PENDING
    # Verified old code, then a manager reissues: consume must not
    # spend the new, never-verified code.
    A.limiter.reset("activate:mem")
    m = _bare({"root": _root(), "mem": _invited()})
    assert m.verify_activation_code("mem", "AC-OLD")
    code, _ = m.issue_activation_code("root", "mem")
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")
    assert m._accounts["mem"].status == A.ACCOUNT_STATUS_PENDING
    # Verifying the current code binds again and consumes once.
    assert m.verify_activation_code("mem", code)
    out = m.consume_activation_code("mem")
    assert out.status == A.ACCOUNT_STATUS_ACTIVE
    assert out.activation_hash == ""
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")


def test_no_code_issued_to_suspended_account():
    A.limiter.reset("activate:mem")
    m = _bare({"root": _root(),
               "mem": _invited(status=A.ACCOUNT_STATUS_SUSPENDED)})
    with pytest.raises(A.AccountError):
        m.issue_activation_code("root", "mem")
    # Pending/active targets still get codes.
    for status in (A.ACCOUNT_STATUS_PENDING, A.ACCOUNT_STATUS_ACTIVE):
        m = _bare({"root": _root(), "mem": _invited(status=status)})
        code, _ = m.issue_activation_code("root", "mem")
        assert code.startswith("AC-")


def test_resolve_role_judges_evil_subclass():
    class Evil(str):
        def strip(self, *a, **k):
            raise RuntimeError(SECRET)

        def lower(self, *a, **k):
            raise RuntimeError(SECRET)

    for role in (Evil("admin"), [SECRET], {"k": SECRET}, "x" * 100000, 123):
        with pytest.raises(A.AccountError) as exc:
            A.resolve_role(role, None)
        assert SECRET not in str(exc.value)
    assert A.resolve_role(None, None) == frozenset()


class _Info:
    activatable = True
    status = PluginStatus.ACTIVE
    error = None
    plugin_id = "x"
    name = "x"
    version = "1"
    kernel_type = "k"
    is_builtin = False
    capabilities = []
    scope = None


def _activate(monkeypatch, registry, plugin_id="x"):
    monkeypatch.setattr(P, "get_plugin_registry", lambda: registry)
    monkeypatch.setattr(P, "admin_claim_ok", lambda payload: True)
    return P.activate_plugin(plugin_id, space_id=None, principal="root",
                             payload={}, context=None)


def test_plugin_activate_gate_and_echoes(monkeypatch):
    called = []

    class Reg:
        def get_plugin(self, pid):
            info = _Info()
            info.activatable = "false"
            return info

        def activate_plugin(self, pid):
            called.append(pid)
            return _Info()

    with pytest.raises(HTTPException) as exc:
        _activate(monkeypatch, Reg())
    assert exc.value.status_code == 409
    assert called == []

    class Missing:
        def get_plugin(self, pid):
            return None

    with pytest.raises(HTTPException) as exc:
        _activate(monkeypatch, Missing(), plugin_id="y" * 5000)
    assert exc.value.status_code == 404
    assert len(str(exc.value.detail)) < 200

    class NoneResult:
        def get_plugin(self, pid):
            return _Info()

        def activate_plugin(self, pid):
            return None

    with pytest.raises(HTTPException) as exc:
        _activate(monkeypatch, NoneResult())
    assert exc.value.status_code == 503


def test_translate_activation_result_is_judged(monkeypatch):
    class Res:
        source_text = {"k": SECRET}
        translated_text = "x" * 100000
        source_language = "en"
        target_language = "zh"
        confidence = float("nan")
        from_cache = "false"

    class Inst:
        def translate_text(self, *a, **k):
            return Res()

    class Reg:
        def get_plugin(self, pid):
            info = _Info()
            info.plugin_id = "translate"
            return info

        def get_loaded_plugin(self, pid):
            return Inst()

    monkeypatch.setattr(P, "get_plugin_registry", lambda: Reg())
    body = P.TranslateRequest(text="hi", target_language="zh")
    with pytest.raises(HTTPException) as exc:
        P.translate_text_endpoint(body, space_id=None, principal="root",
                                  context=None)
    assert exc.value.status_code == 503
    assert SECRET not in str(exc.value.detail)

    class Boom:
        def translate_text(self, *a, **k):
            raise ValueError(f"bad {SECRET}")

    class Reg2(Reg):
        def get_loaded_plugin(self, pid):
            return Boom()

    monkeypatch.setattr(P, "get_plugin_registry", lambda: Reg2())
    with pytest.raises(HTTPException) as exc:
        P.translate_text_endpoint(body, space_id=None, principal="root",
                                  context=None)
    assert exc.value.status_code == 400
    assert SECRET not in str(exc.value.detail)
