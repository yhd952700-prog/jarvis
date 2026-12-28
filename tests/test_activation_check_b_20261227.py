"""Activation check b 2026-12-27: residual activation faces.

First batch bound verify/consume, issuance state, role judging,
the plugin gate and the translate result.  Probe-proved residue:

- an evil-eq stored status passed the pending/active tuple test
  and activated; an evil dict subclass forged the verified stamp
  so a bare consume activated.
- verify-then-exhaust: wrong guesses after a good verify spent
  the attempt cap yet consume still activated.
- the gateway plugin activate returned HTTP 200 success-shaped
  bodies for FAILED, garbage-dict and other-plugin results,
  with raw error text riding.
- translate skipped activation when info.status was evil-eq,
  and the kernel read evil-eq status as ACTIVE.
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


class EvilEq:
    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


def _bare(nodes):
    m = object.__new__(IdentityManager)
    m._lock = threading.RLock()
    m._accounts = nodes
    m._persist_account = lambda n: True
    m._account_audit = lambda **k: None
    m._audit_denial = lambda **k: None
    return m


def _invited(**kw):
    base = dict(principal="mem", parent_id="root", depth=1,
                root_id="root", permissions=frozenset(),
                status=A.ACCOUNT_STATUS_PENDING,
                activation_hash=A.hash_code("AC-OLD"),
                activation_expires_at=A.expires_at())
    base.update(kw)
    return A.AccountNode(**base)


def test_evil_status_and_evil_stamps_never_activate():
    A.limiter.reset("activate:mem")
    m = _bare({"mem": _invited(status=EvilEq())})
    with pytest.raises(A.AccountError):
        m.verify_activation_code("mem", "AC-OLD")
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")

    class EvilDict(dict):
        def get(self, key, default=None):
            return A.hash_code("AC-OLD")

    m = _bare({"mem": _invited()})
    m._verified_activation = EvilDict()
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")
    assert m._accounts["mem"].status == A.ACCOUNT_STATUS_PENDING


def test_exhausted_attempts_invalidate_verified_stamp():
    A.limiter.reset("activate:mem")
    m = _bare({"mem": _invited()})
    assert m.verify_activation_code("mem", "AC-OLD")
    for _ in range(A.MAX_ACTIVATION_ATTEMPTS):
        with pytest.raises(A.AccountError):
            m.verify_activation_code("mem", "WRONG")
    with pytest.raises(A.AccountError):
        m.consume_activation_code("mem")
    assert m._accounts["mem"].status == A.ACCOUNT_STATUS_PENDING


class _Info:
    activatable = True
    status = PluginStatus.REGISTERED
    error = None
    plugin_id = "x"
    name = "x"
    version = "1"
    kernel_type = "k"
    is_builtin = False
    capabilities = []
    scope = None


def _activate(monkeypatch, registry):
    monkeypatch.setattr(P, "get_plugin_registry", lambda: registry)
    monkeypatch.setattr(P, "admin_claim_ok", lambda payload: True)
    return P.activate_plugin("x", space_id=None, principal="root",
                             payload={}, context=None)


def test_gateway_activation_failure_is_not_200(monkeypatch):
    def reg(result):
        class Reg:
            def get_plugin(self, pid):
                return _Info()

            def activate_plugin(self, pid):
                return result
        return Reg()

    failed = _Info()
    failed.status = PluginStatus.FAILED
    failed.error = f"boom {SECRET}"
    other = _Info()
    other.status = PluginStatus.ACTIVE
    other.plugin_id = "other"
    evil = _Info()
    evil.status = EvilEq()
    for result in (failed, {"k": SECRET}, other, evil, "active"):
        with pytest.raises(HTTPException) as exc:
            _activate(monkeypatch, reg(result))
        assert exc.value.status_code == 503
        assert SECRET not in str(exc.value.detail)

    good = _Info()
    good.status = PluginStatus.ACTIVE
    out = _activate(monkeypatch, reg(good))
    assert out["active"] is True and out["plugin_id"] == "x"


def test_translate_evil_status_still_activates(monkeypatch):
    calls = []

    class Inst:
        def translate_text(self, *a, **k):
            class R:
                source_text = "hi"
                translated_text = "x"
                source_language = "en"
                target_language = "zh"
                confidence = 0.9
                from_cache = False
            return R()

    info = _Info()
    info.plugin_id = "translate"
    info.status = EvilEq()

    class Reg:
        def get_plugin(self, pid):
            return info

        def get_loaded_plugin(self, pid):
            return Inst()

        def activate_plugin(self, pid):
            calls.append(pid)
            info.status = PluginStatus.ACTIVE
            return info

    monkeypatch.setattr(P, "get_plugin_registry", lambda: Reg())
    body = P.TranslateRequest(text="hi", target_language="zh")
    out = P.translate_text_endpoint(body, space_id=None,
                                    principal="root", context=None)
    assert calls == ["translate"]
    assert out["translated_text"] == "x"
