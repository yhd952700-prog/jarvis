"""认证会话扫查第二批负测: 节点 status 三面一致、auth_me 畸形 metadata、
totp 畸形记录字段 fail-closed。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import src.kernels.identity as identity_module
import src.security as security_module
from src.gateway import auth, totp


class _Node:
    def __init__(self, status="active", epoch=3):
        self.status = status
        self.security_epoch = epoch
        self.is_root = True
        self.source = "local"
        self.depth = 0

    @property
    def is_active(self):
        return self.status == "active"


class _Manager:
    def __init__(self, node):
        self._node = node

    def get_account(self, principal):
        return self._node if principal == "jarvis" else None

    def account_nodes(self):
        return {"jarvis": self._node} if self._node else {}


@pytest.fixture
def fake_manager(monkeypatch):
    def install(node):
        monkeypatch.setattr(
            identity_module, "get_identity_manager", lambda: _Manager(node))
    return install


def _identity():
    return SimpleNamespace(
        permissions={"owner"}, metadata={}, principal="jarvis",
        scope=SimpleNamespace(value="L0"),
        status=SimpleNamespace(value="active"))


@pytest.mark.parametrize("status", ["suspended", "deleted", "pending_approval"])
def test_issue_token_for_non_active_node_refused(monkeypatch, fake_manager, status):
    fake_manager(_Node(status=status))
    monkeypatch.setattr(auth, "_human_identity", lambda p: _identity())
    with pytest.raises(auth.AuthError) as exc:
        auth.issue_token_for("jarvis")
    assert exc.value.status_code == 403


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
        raise AssertionError("non-active node must not reach rotation")


@pytest.mark.parametrize("status", ["suspended", "deleted"])
def test_refresh_non_active_node_refused_and_revoked(
        monkeypatch, fake_manager, status):
    fake_manager(_Node(status=status, epoch=3))
    monkeypatch.setattr(auth, "_human_identity", lambda p: _identity())
    payload = SimpleNamespace(
        sub="jarvis", metadata={"account_epoch": 3, "client": "web"})
    handler = _RefreshHandler(payload)
    monkeypatch.setattr(security_module, "get_jwt_handler", lambda: handler)
    monkeypatch.setattr(auth, "_audit", lambda *a, **k: True)
    with pytest.raises(HTTPException) as exc:
        auth.auth_refresh(auth.RefreshRequest(refresh_token="r-token-0123456789"))
    assert exc.value.status_code == 403
    assert handler.revoked == ["r-token-0123456789"]


@pytest.mark.parametrize("metadata", [["not-a-dict"], "not-a-dict", 42])
def test_auth_me_malformed_metadata_no_crash(monkeypatch, fake_manager, metadata):
    fake_manager(_Node())
    monkeypatch.setattr(auth, "_human_identity", lambda p: _identity())
    payload = SimpleNamespace(
        sub="jarvis", metadata=metadata, exp=123)
    result = auth.auth_me(payload=payload)
    assert result["client"] is None
    assert result["principal"] == "jarvis"


def _totp_record(**overrides):
    record = totp._empty_record()
    record.update({"enabled": True, "secret_enc": "enc"})
    record.update(overrides)
    return record


@pytest.fixture
def totp_env(monkeypatch):
    totp.reset_rate_limit()
    monkeypatch.setattr(totp, "_put_record", lambda p, r: None)
    monkeypatch.setattr(totp, "_decrypt_secret", lambda p, s: "JBSWY3DPEHPK3PXP")
    # 正确码命中时间步 100, 让校验走到 last_used_step 比对
    monkeypatch.setattr(
        totp, "verify_totp_code",
        lambda secret, code, now=None: 100 if code == "123456" else None)
    return "123456"


@pytest.mark.parametrize("last_used", ["abc", [1], {"x": 1}, True])
def test_totp_malformed_last_used_step_fail_closed(
        monkeypatch, totp_env, last_used):
    record = _totp_record(last_used_step=last_used)
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    with pytest.raises(totp.TotpStoreError):
        totp.verify_login_second_factor("jarvis", totp_env)


@pytest.mark.parametrize("hashes", ["not-a-list", {"a": 1}, 42])
def test_totp_malformed_backup_hashes_fail_closed(monkeypatch, totp_env, hashes):
    record = _totp_record(backup_hashes=hashes)
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    with pytest.raises(totp.TotpStoreError):
        totp.verify_login_second_factor("jarvis", "000000")


def test_totp_backup_codes_remaining_malformed(monkeypatch):
    record = _totp_record(backup_hashes=42)
    monkeypatch.setattr(totp, "_get_record", lambda p: dict(record))
    assert totp.backup_codes_remaining("jarvis") == 0
