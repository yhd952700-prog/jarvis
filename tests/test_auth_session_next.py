"""认证会话下一片负测: human: 前缀令牌的账号撤销/epoch 预检、refresh 畸形
epoch fail-closed、logout refresh 验签绑主体。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import src.kernels.identity as identity_module
import src.security as security_module
from src.gateway import auth, policy


class _Node:
    def __init__(self, status="active", epoch=3):
        self.status = status
        self.security_epoch = epoch


class _Manager:
    def __init__(self, node):
        self._node = node

    def get_account(self, principal):
        # 账号树精确键: 只有裸主体名查得到 (与内核 _account_of 同口径)。
        return self._node if principal == "jarvis" else None


@pytest.fixture
def fake_manager(monkeypatch):
    def install(node):
        monkeypatch.setattr(
            identity_module, "get_identity_manager", lambda: _Manager(node))
    return install


def _payload(sub="human:jarvis", metadata=None):
    return SimpleNamespace(sub=sub, metadata=metadata or {})


def test_policy_precheck_human_prefix_suspended_refused(fake_manager):
    fake_manager(_Node(status="suspended"))
    with pytest.raises(HTTPException) as exc:
        policy._account_revocation_precheck(_payload(metadata={"account_epoch": 3}))
    assert exc.value.status_code == 403


def test_policy_precheck_human_prefix_epoch_mismatch_refused(fake_manager):
    fake_manager(_Node(status="active", epoch=3))
    with pytest.raises(HTTPException) as exc:
        policy._account_revocation_precheck(_payload(metadata={"account_epoch": 0}))
    assert exc.value.status_code == 401


def test_policy_precheck_human_prefix_current_epoch_passes(fake_manager):
    fake_manager(_Node(status="active", epoch=3))
    policy._account_revocation_precheck(_payload(metadata={"account_epoch": 3}))


def test_account_epoch_and_node_normalize_human_prefix(fake_manager):
    fake_manager(_Node(epoch=3))
    assert auth._account_epoch("human:jarvis") == 3
    assert auth._account_node("human:jarvis") is not None
    assert auth._account_epoch("jarvis") == 3


class _RefreshHandler:
    def __init__(self, payload):
        self._payload = payload
        self.revoked = []

    def validate_refresh_token(self, token):
        return self._payload

    def revoke_token(self, token):
        self.revoked.append(token)
        return True

    def refresh_access_token(self, token, rotate=True):  # pragma: no cover
        raise AssertionError("malformed epoch must not reach rotation")


@pytest.mark.parametrize("metadata", [
    {"account_epoch": "abc"},
    {"account_epoch": [3]},
    {"account_epoch": True},
    ["not-a-dict"],
])
def test_refresh_malformed_epoch_fail_closed_401(
        monkeypatch, fake_manager, metadata):
    fake_manager(_Node(epoch=3))
    monkeypatch.setattr(auth, "_human_identity", lambda p: object())
    handler = _RefreshHandler(_payload(metadata=metadata))
    monkeypatch.setattr(security_module, "get_jwt_handler", lambda: handler)
    monkeypatch.setattr(auth, "_audit", lambda *a, **k: True)
    with pytest.raises(HTTPException) as exc:
        auth.auth_refresh(auth.RefreshRequest(refresh_token="r-token-0123456789"))
    assert exc.value.status_code == 401
    assert handler.revoked == ["r-token-0123456789"]


class _LogoutHandler:
    def __init__(self, access_sub, refresh_sub, refresh_type="refresh"):
        self._access_sub = access_sub
        self._refresh_sub = refresh_sub
        self._refresh_type = refresh_type
        self.revoked = []

    def decode_signature_only(self, token, verify_exp=False):
        if token == "access-token":
            return SimpleNamespace(sub=self._access_sub, token_type="access")
        if token == "refresh-token":
            return SimpleNamespace(
                sub=self._refresh_sub, token_type=self._refresh_type)
        raise ValueError("forged")

    def revoke_token(self, token):
        self.revoked.append(token)
        return True


def _logout(monkeypatch, handler):
    monkeypatch.setattr(security_module, "get_jwt_handler", lambda: handler)
    monkeypatch.setattr(auth, "_audit", lambda *a, **k: True)
    return auth.auth_logout(
        body={"refresh_token": "refresh-token"},
        x_jarvis_token="Bearer access-token",
        authorization=None,
    )


def test_logout_refresh_other_subject_not_revoked(monkeypatch):
    handler = _LogoutHandler("jarvis", "someone-else")
    out = _logout(monkeypatch, handler)
    assert out["revoked"] is True
    assert out["refresh_revoked"] is False
    assert handler.revoked == ["access-token"]


def test_logout_refresh_forged_not_revoked(monkeypatch):
    handler = _LogoutHandler("jarvis", "jarvis")
    handler.decode_signature_only = (
        lambda token, verify_exp=False: (_ for _ in ()).throw(ValueError("x"))
        if token == "refresh-token"
        else SimpleNamespace(sub="jarvis", token_type="access"))
    out = _logout(monkeypatch, handler)
    assert out["refresh_revoked"] is False
    assert handler.revoked == ["access-token"]


def test_logout_refresh_same_subject_normalized_revoked(monkeypatch):
    handler = _LogoutHandler("human:jarvis", "jarvis")
    out = _logout(monkeypatch, handler)
    assert out["refresh_revoked"] is True
    assert handler.revoked == ["access-token", "refresh-token"]


def test_logout_refresh_wrong_token_type_not_revoked(monkeypatch):
    handler = _LogoutHandler("jarvis", "jarvis", refresh_type="access")
    out = _logout(monkeypatch, handler)
    assert out["refresh_revoked"] is False
    assert handler.revoked == ["access-token"]
