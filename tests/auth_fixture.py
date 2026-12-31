"""测试夹具：绕过已删除的注册/登录 HTTP 路由，直接用身份内核造主体+令牌。

背景（2026-12-21 遗留清理批2）：Hughes 单用户定位，注册/登录/邀请/多用户
17 条 HTTP 路由删除（POST /v1/accounts/register、self-register、
GET/PATCH self-registration、activate、{principal}/activation-code、
recovery/reset、recovery/rotate、POST /v1/accounts、
PATCH {principal}/status、POST /v1/auth/login、GET /v1/auth/config、
GET/POST /v1/owner/members、PATCH owner/members/{p}/permissions、
PATCH owner/members/{p}/status、POST /v1/companies/{id}/member-email/check）。
锁屏取方案 A：``gateway.auth.authenticate()`` 内部保留。

原先大量测试只是借 register/login 拿一枚令牌当夹具。迁移后夹具式调用
改走本模块：身份内核真实建根/成员、``rotate_credential`` 真实写凭据、
``issue_token_for`` 真实签发令牌，多主体隔离语义不变（每个主体一枚
真实令牌、成员挂在根下、权限按角色预设）。这里**不**拦截 TestClient、
不冒充路由存在；专门测注册/登录/激活/找回/邀请行为本身的用例应删除
或改断言 404，不要用本模块把已删行为救活。
"""
from __future__ import annotations

import json
from typing import Any, Dict, Iterable, Optional


def ensure_test_principal(
    principal: str,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    *,
    role: Optional[str] = None,
    permissions: Optional[Iterable[str]] = None,
    actor: Optional[str] = None,
) -> Dict[str, Any]:
    """确保 ``principal`` 是可登录的人类主体，返回含 ``access_token`` 的 dict。

    * 无根账号时：``register_root_account`` 建唯一根（返回 dict 带
      ``recovery_code``，与旧 register 响应同名）；
    * 有根且主体不存在时：``create_member_account(actor=root)`` 建成员
      （默认 ``operator`` 角色，与旧 ``POST /v1/accounts`` 夹具语义一致；
      显式传 ``role``/``permissions`` 时按传入的来，返回 dict 带
      ``activation_code``；``actor`` 给定时挂在该主体下，保持多层
      账号树的深度/子树隔离语义）；
    * 主体已存在时：幂等，不重建（旧 register 的 409 行为不在夹具层
      复刻——测那个行为的用例已改断言路由 404）。

    ``password`` 给定时经 ``rotate_credential`` 真实写入凭据，后续
    ``authenticate()`` 内部校验仍可用同一密码。令牌由
    ``issue_token_for`` 真实签发，形状与旧 login 响应一致
    （access_token/refresh_token/principal/scope/permissions/is_root…）。
    """
    from src.gateway.auth import issue_token_for, rotate_credential
    from src.kernels.identity import get_identity_manager

    pid = str(principal or "").strip()
    if not pid:
        raise ValueError("principal must not be empty")
    manager = get_identity_manager()
    extra: Dict[str, Any] = {}

    if manager.get_identity_by_principal(pid) is None:
        root = manager.account_root()
        if root is None:
            node, recovery_code = manager.register_root_account(
                pid, display_name=display_name
            )
            extra["recovery_code"] = recovery_code
            extra["is_root"] = True
        else:
            node, activation_code = manager.create_member_account(
                actor=actor or root.principal,
                principal=pid,
                permissions=permissions,
                role=role if (role or permissions is not None) else "operator",
                display_name=display_name,
            )
            extra["activation_code"] = activation_code
            extra["is_root"] = False
        extra["account"] = {
            "principal": node.principal,
            "is_root": bool(node.is_root),
            "status": node.status,
            "permissions": sorted(node.permissions),
        }
    else:
        node = manager.get_account(pid)
        extra["is_root"] = bool(node.is_root) if node is not None else False
        extra["account"] = {
            "principal": pid,
            "is_root": extra["is_root"],
            "status": node.status if node is not None else "active",
            "permissions": sorted(node.permissions) if node is not None else [],
        }

    if password:
        rotate_credential(pid, password)
    token = issue_token_for(pid)
    # issue_token_for 的 is_root/is_owner 以账号树为准，覆盖 extra 里的同名键
    # 之前先留住 recovery/activation 码（token dict 里没有这两键）。
    merged = {**extra, **token}
    for key in ("recovery_code", "activation_code", "account"):
        if key in extra:
            merged[key] = extra[key]
    return merged


def auth_headers(
    principal: str,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    **kwargs: Any,
) -> Dict[str, str]:
    """``ensure_test_principal`` + 直接给 ``Authorization`` 头 dict。"""
    token = ensure_test_principal(principal, password, display_name, **kwargs)
    return {"Authorization": f"Bearer {token['access_token']}"}


class FakeResponse:
    """最小响应包装：只为让夹具式旧调用点少改形状（status_code/json/text）。

    它不是路由的替身——构造它之前主体与令牌已经真实建好/签发；
    断言已删路由行为（409/401/403…）的用例不得用它，应改断言 404。
    """

    def __init__(self, payload: Dict[str, Any], status_code: int = 200) -> None:
        self._payload = dict(payload)
        self.status_code = status_code
        self.headers: Dict[str, str] = {}

    def json(self) -> Dict[str, Any]:
        return dict(self._payload)

    @property
    def text(self) -> str:
        return json.dumps(self._payload, ensure_ascii=False, default=str)


def register_response(
    principal: str,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    **kwargs: Any,
) -> FakeResponse:
    """旧 ``POST /v1/accounts/register`` 夹具调用的替代（200 + account/recovery_code）。"""
    return FakeResponse(
        ensure_test_principal(principal, password, display_name, **kwargs)
    )


def login_response(
    principal: str,
    password: Optional[str] = None,
    secret: Optional[str] = None,
    **kwargs: Any,
) -> FakeResponse:
    """旧 ``POST /v1/auth/login`` 夹具调用的替代（200 + access_token…）。

    只用于拿令牌的夹具点：主体不存在时会按 ensure 语义建好。错密码/
    停用/TOTP 等登录行为本身的用例已删除或改断言 404，不得走这里。
    """
    kwargs.pop("client", None)
    kwargs.pop("totp_code", None)
    return FakeResponse(
        ensure_test_principal(principal, password or secret, **kwargs)
    )


def self_register_response(
    principal: str,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    **kwargs: Any,
) -> FakeResponse:
    """旧 ``POST /v1/accounts/self-register`` 夹具调用的替代。

    自助注册旧语义是最小权限成员（SELF_SERVICE_SCOPES）；未显式给
    role/permissions 时按该作用域集建成员，保持隔离语义。
    """
    if "role" not in kwargs and "permissions" not in kwargs:
        from src.kernels.identity import _accounts

        kwargs["permissions"] = list(_accounts.SELF_SERVICE_SCOPES)
    return FakeResponse(
        ensure_test_principal(principal, password, display_name, **kwargs)
    )


def create_member_response(
    principal: str,
    password: Optional[str] = None,
    display_name: Optional[str] = None,
    **kwargs: Any,
) -> FakeResponse:
    """旧 ``POST /v1/accounts``（建成员）夹具调用的替代（带 activation_code）。"""
    return FakeResponse(
        ensure_test_principal(principal, password, display_name, **kwargs)
    )


def activate_response(
    principal: str,
    password: Optional[str] = None,
    secret: Optional[str] = None,
    new_password: Optional[str] = None,
    **_ignored: Any,
) -> FakeResponse:
    """旧 ``POST /v1/accounts/activate`` 夹具调用的替代。

    激活码校验行为本身已随路由删除；夹具点只需主体可用 + 密码落凭据
    + 令牌，故忽略 activation_code/code 等入参。
    """
    return FakeResponse(
        ensure_test_principal(principal, password or secret or new_password)
    )
