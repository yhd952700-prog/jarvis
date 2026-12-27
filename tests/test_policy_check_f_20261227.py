"""policy-check-f: gateway policy residual shapes fail-closed."""
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import src.gateway.policy as policy
import src.kernels.identity as identity


class _Evil(dict):
    def get(self, key, default=None):
        raise RuntimeError("SECRET-LEAK")


def test_host_confirm_enabled_strict_bool():
    for bad in ("false", "true", 0, 1, "yes"):
        with pytest.raises(ValidationError):
            policy.HostCommandConfirmRequest(enabled=bad)
    assert policy.HostCommandConfirmRequest(enabled=False).enabled is False
    assert policy.HostCommandConfirmRequest(enabled=True).enabled is True


def test_optional_bearer_all_headers(monkeypatch):
    seen = {}

    def fake_require(a=None, b=None, c=None):
        seen.update(a=a, b=b, c=c)
        return "payload"

    monkeypatch.setattr(policy, "require_bearer_payload", fake_require)
    # Garbage private header must not shadow a valid legacy header.
    assert policy.optional_bearer_payload(
        "garbage", "Bearer abc.def.ghi", None) == "payload"
    assert seen == {"a": "garbage", "b": "Bearer abc.def.ghi", "c": None}
    assert policy.optional_bearer_payload(
        None, None, "Bearer abc.def.ghi") == "payload"
    assert seen == {"a": None, "b": None, "c": "Bearer abc.def.ghi"}
    assert policy.optional_bearer_payload(None, None, None) is None


def _install_node(monkeypatch, node):
    class _Mgr:
        def get_account(self, subject):
            return node

    monkeypatch.setattr(identity, "get_identity_manager", lambda: _Mgr())


def test_epoch_strict_both_sides(monkeypatch):
    node = SimpleNamespace(status="active", security_epoch=1)
    _install_node(monkeypatch, node)
    for bad in (True, 1.9, "1", " 1 ", [1], None):
        payload = SimpleNamespace(
            sub="alice", metadata={"account_epoch": bad})
        with pytest.raises(HTTPException) as exc:
            policy._account_revocation_precheck(payload)
        assert exc.value.status_code == 401
    policy._account_revocation_precheck(SimpleNamespace(
        sub="alice", metadata={"account_epoch": 1}))
    # Garbage node epoch: fail-closed 401, never a bare TypeError.
    _install_node(monkeypatch, SimpleNamespace(
        status="active", security_epoch={"x": 1}))
    with pytest.raises(HTTPException) as exc:
        policy._account_revocation_precheck(SimpleNamespace(
            sub="alice", metadata={"account_epoch": 1}))
    assert exc.value.status_code == 401


def test_container_sub_never_repr_lookup(monkeypatch):
    seen = []

    class _Mgr:
        def get_account(self, subject):
            seen.append(subject)
            return None

    monkeypatch.setattr(identity, "get_identity_manager", lambda: _Mgr())
    policy._account_revocation_precheck(SimpleNamespace(
        sub={"api_key": "SECRET"}, metadata={}))
    assert seen == []


def test_evil_metadata_never_runs_hook():
    payload = SimpleNamespace(
        sub="alice", roles=[], permissions=[],
        metadata=_Evil(kind="human", scope="L0"))
    with pytest.raises(HTTPException) as exc:
        policy._human_claims(payload)
    assert exc.value.status_code == 403
    assert policy.admin_claim_ok(payload) is False
    # Idle precheck: evil metadata reads empty, no hook, no crash.
    assert policy._idle_lock_precheck(payload) is None


def test_approval_request_bounded():
    for actions in (["a"] * 10000, [""], ["  "], ["a" * 10000],
                    ["a\nb"]):
        with pytest.raises(ValidationError):
            policy.PolicyApprovalRequest(actions=actions, target="t")
    for target in (" ", "\n", "x" * 10000, "a\nb"):
        with pytest.raises(ValidationError):
            policy.PolicyApprovalRequest(actions=["a"], target=target)
    ok = policy.PolicyApprovalRequest(
        actions=["kernel.write"], target="resource-1")
    assert ok.actions == ["kernel.write"]


def test_risk_tier_garbage_unknown_not_crash():
    req = SimpleNamespace(
        pending_id="", actions=[{"x": 1}, None, 123],
        confirm_wildcard="false")
    assert policy._approval_risk_tier(req) == "UNKNOWN"
    with pytest.raises(HTTPException) as exc:
        policy._refuse_remote_approval(req)
    assert exc.value.status_code == 403
