"""Wave 4 P1-2 加强验收（Hughes 2026-12-10 06:21 PST 专项验收口径）。

A 线 §10 只覆盖：两次连续刷新保 kind、两次刷新后 human 门禁、单次刷新
metadata 全量、遗留无 kind 刷新拒绝。本文件补 Hughes 加强检查点：

1. 首次认证身份正确（登录式签发：sub/kind/client/scope/account_epoch/
   roles/permissions 全项）。
2. 连续五次刷新：kind=human 始终保留、metadata 字段稳定、human 门禁每次过。
3. 刷新前后权限一致：roles/permissions 与 admin 判定在两次刷新后不变
   （登录式签发——refresh 直接带 roles/permissions，见 auth._issue_token_pair）。
4. Bot/用户不混淆：非 human kind（service）刷新两次仍为 service，human
   门禁每次拒 403，绝不被提升为 human；无 kind 的 refresh 直接拒绝刷新。
5. 异常状态：过期 refresh、已吊销 refresh、轮换后旧 refresh 复用均拒绝。

修复前预期：测试 2（五次刷新）在第 2 次刷新丢 kind 失败；测试 3 在第 2 次
刷新丢 roles/permissions、admin 判定翻转为 False 失败（create_token_pair
只把 roles/permissions 写进 access，不写进 refresh，刷新链第二轮即丢）。
"""
from __future__ import annotations

import pytest
import jwt as pyjwt
from fastapi import HTTPException

from src.common.token_value import metadata_clean, metadata_or_raise
from src.gateway.policy import _human_claims, _is_admin_claim
from src.security.jwt_handler import JWTHandler, TokenType


def _human_metadata(**over):
    md = {"kind": "human", "client": "web", "scope": "L7", "account_epoch": 3}
    md.update(over)
    return md


def _login_style_pair(handler, subject="nina", roles=("admin",),
                      permissions=("bots:write",)):
    """仿 auth._issue_token_pair：refresh 直接带 roles/permissions 签发。"""
    metadata = _human_metadata()
    access, _ = handler.create_token(
        subject=subject, token_type=TokenType.ACCESS, scopes=["console"],
        roles=list(roles), permissions=list(permissions),
        metadata=dict(metadata), device_id="web")
    refresh, _ = handler.create_token(
        subject=subject, token_type=TokenType.REFRESH, scopes=["console"],
        roles=list(roles), permissions=list(permissions),
        metadata=dict(metadata), device_id="web")
    return {"access_token": access, "refresh_token": refresh}


def test_first_auth_identity_correct():
    """首次认证：身份信息全项正确，human 门禁与 admin 判定均过。"""
    handler = JWTHandler()
    pair = _login_style_pair(handler)
    access = handler.validate_access_token(pair["access_token"])
    assert access.sub == "nina"
    assert access.metadata.get("kind") == "human"
    assert access.metadata.get("client") == "web"
    assert access.metadata.get("scope") == "L7"
    assert access.metadata.get("account_epoch") == 3
    assert list(access.roles or []) == ["admin"]
    assert list(access.permissions or []) == ["bots:write"]
    subject, metadata = _human_claims(access)
    assert subject == "nina" and metadata.get("kind") == "human"
    assert _is_admin_claim(access, access.metadata) is True


def test_five_consecutive_refreshes_keep_kind_and_human_gate():
    """连续五次刷新：kind=human 始终保留，metadata 稳定，门禁每次过。"""
    handler = JWTHandler()
    pair = handler.create_token_pair(
        subject="olga", scopes=["console"], roles=["admin"],
        permissions=["bots:write"], metadata=_human_metadata())
    current = pair["refresh_token"]
    for i in range(1, 6):
        new_pair = handler.refresh_access_token(current)
        access = handler.validate_access_token(new_pair["access_token"])
        refresh = handler.validate_refresh_token(new_pair["refresh_token"])
        assert access.metadata.get("kind") == "human", f"第 {i} 次刷新 access 丢 kind"
        assert refresh.metadata.get("kind") == "human", f"第 {i} 次刷新 refresh 丢 kind"
        assert access.metadata.get("client") == "web"
        assert access.metadata.get("scope") == "L7"
        assert access.metadata.get("account_epoch") == 3
        subject, metadata = _human_claims(access)
        assert subject == "olga" and metadata.get("kind") == "human"
        current = new_pair["refresh_token"]


def test_roles_permissions_and_admin_survive_two_refreshes():
    """刷新前后权限一致：roles/permissions 与 admin 判定两次刷新后不变。"""
    handler = JWTHandler()
    pair = _login_style_pair(handler)
    current = pair["refresh_token"]
    for i in range(1, 3):
        new_pair = handler.refresh_access_token(current)
        access = handler.validate_access_token(new_pair["access_token"])
        assert list(access.roles or []) == ["admin"], f"第 {i} 次刷新丢 roles"
        assert list(access.permissions or []) == ["bots:write"], f"第 {i} 次刷新丢 permissions"
        assert _is_admin_claim(access, access.metadata) is True, f"第 {i} 次刷新丢 admin"
        current = new_pair["refresh_token"]


def test_nonhuman_kind_never_promoted_to_human():
    """非 human kind 刷新两次仍为原 kind，human 门禁每次拒 403，绝不提升。"""
    handler = JWTHandler()
    pair = handler.create_token_pair(
        subject="svc-1", scopes=["console"],
        metadata={"kind": "service", "client": "web", "scope": "L7"})
    current = pair["refresh_token"]
    for i in range(1, 3):
        new_pair = handler.refresh_access_token(current)
        access = handler.validate_access_token(new_pair["access_token"])
        refresh = handler.validate_refresh_token(new_pair["refresh_token"])
        assert access.metadata.get("kind") == "service", f"第 {i} 次刷新 kind 被改写"
        assert refresh.metadata.get("kind") == "service"
        with pytest.raises(HTTPException) as excinfo:
            _human_claims(access)
        assert excinfo.value.status_code == 403, f"第 {i} 次刷新后 service 竟过 human 门禁"
        current = new_pair["refresh_token"]


def test_kindless_refresh_token_cannot_refresh():
    """无 kind 的 refresh（任何来源）直接拒绝刷新，不降级、不提升。"""
    handler = JWTHandler()
    refresh, _ = handler.create_token(
        subject="ghost", token_type=TokenType.REFRESH,
        metadata={"access_jti": "some-access-jti"})
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.refresh_access_token(refresh)


def test_expired_refresh_rejected():
    """过期 refresh 拒绝刷新。口径：JWTHandler 默认 leeway=30 秒抗时钟跳变，
    exp 后 30 秒内仍算有效；ttl=1 签发后等 32 秒（越过 leeway）再刷新必拒。
    ttl<=0 会被 create_token 钳制为 1，不可直接签发过期令牌。"""
    import time

    handler = JWTHandler()
    assert handler.leeway == 30
    refresh, _ = handler.create_token(
        subject="expired", token_type=TokenType.REFRESH, ttl=1,
        metadata=_human_metadata())
    time.sleep(32)
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.refresh_access_token(refresh)


def test_revoked_refresh_rejected():
    """已吊销 refresh 拒绝刷新。"""
    handler = JWTHandler()
    pair = handler.create_token_pair(subject="revoked", metadata=_human_metadata())
    payload = handler.validate_refresh_token(pair["refresh_token"])
    handler.revoke_refresh_token(payload.jti)
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.refresh_access_token(pair["refresh_token"])


def test_reused_rotated_refresh_rejected():
    """轮换后旧 refresh 复用（重复刷新）拒绝：旧 refresh 已吊销。"""
    handler = JWTHandler()
    pair = handler.create_token_pair(subject="reuse", metadata=_human_metadata())
    handler.refresh_access_token(pair["refresh_token"])
    with pytest.raises(pyjwt.InvalidTokenError):
        handler.refresh_access_token(pair["refresh_token"])


def test_uuid_access_jti_metadata_not_refused_as_pii():
    """CI run 53218272052 shard11: create_token_pair 把新 access 的
    uuid jti 写进 refresh metadata，metadata 判定把约 0.4% 的 uuid
    数字串误读为电话/银行卡，刷新随机 ValueError；解码 clean 面
    还会静默丢 access_jti。uuid 形值两面都必须保留，非 uuid 的
    真电话串仍拒绝（不放宽）。"""
    for jti in ("7bec6c04-f518-40e0-ba34-173d37efaf74",   # 银行卡形
                "41b22438-0916-49ae-88d4-074223307943"):  # 电话形
        md = {"kind": "human", "access_jti": jti}
        assert metadata_or_raise(md)["access_jti"] == jti
        assert metadata_clean(md)["access_jti"] == jti
    with pytest.raises(ValueError):
        metadata_or_raise({"kind": "human", "note": "13800138000"})
