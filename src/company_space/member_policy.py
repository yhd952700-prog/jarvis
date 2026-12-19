"""成员管理授权的单一校验口径（P1 第 6 项收敛，2026-12-18）。

此前两套成员管理 API 授权不一致：主面 /v1/spaces 只限创建者/根账号
加人、且只能拉自己子树里的人、角色只许 member/admin；company-spaces
面 admin 可加任意字符串 principal 并授 owner、admin 可删公司。

收敛后两面共用本模块同一校验函数，口径取更严一侧：
- 加成员：actor 须 owner/admin；target principal 必须真实存在
  （存在性由调用方按各自可见口径判定后传入）；``role:`` 前缀保留名
  一律拒绝（Casbin 命名空间碰撞，见 common/principal_names.py）。
- 授 owner：仅 owner（admin 授 owner 拒绝，防 admin 自我提权链）。
- 改/删既有 owner 成员：仅 owner（admin 不得降级/移除 owner）。
- 删公司：仅 owner（admin 删公司拒绝；主面删空间本就只限
  创建者/根账号，company-spaces 面与之同口径）。

本模块只做判定、不碰 DB/HTTP：拒绝抛 MemberPolicyError，携带建议
HTTP 状态与稳定错误码，两面各自映射响应形状（主面存在性拒绝仍走
中性 404，不泄露账号存在性）。
"""
from __future__ import annotations

from typing import Optional

from ..common.principal_names import is_reserved_role_principal
from .roles import SPACE_ADMIN_ROLES

#: 可管理成员的 actor 角色 = SPACE_ADMIN_ROLES（唯一真相 .roles，
#: B-04；零依赖模块，无循环依赖，不再独立定义第二份）。
MEMBER_MANAGER_ROLES = SPACE_ADMIN_ROLES


class MemberPolicyError(PermissionError):
    """成员管理授权拒绝。status/code 供网关映射，message 中文。"""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def validate_member_grant(actor_role: str, target_principal: str,
                          target_role: str, *,
                          target_exists: bool,
                          existing_role: Optional[str] = None) -> None:
    """加成员 / 改成员角色的统一校验。全部通过才返回 None。

    existing_role 为 target 当前角色（加成员时 None，改角色时传入）：
    既有 owner 只能由 owner 改动。
    """
    target = str(target_principal or "").strip()
    # 保留名只拒新加；存量同名成员仍可改角色/移除清理（靠
    # Casbin principal: 前缀+双判交集兜底，不借名越权）。
    if not target or (existing_role is None
                      and is_reserved_role_principal(target)):
        raise MemberPolicyError(
            422, "reserved_principal",
            "账号名无效：role: 前缀为系统保留，不能作为成员账号。")
    if actor_role not in MEMBER_MANAGER_ROLES:
        raise MemberPolicyError(
            403, "space_admin_required",
            "只有 Space 的 owner/admin 能管理成员。")
    if not target_exists:
        raise MemberPolicyError(
            404, "principal_not_found", "找不到该账号。")
    if target_role == "owner" and actor_role != "owner":
        raise MemberPolicyError(
            403, "owner_grant_requires_owner",
            "只有 owner 能授予 owner 角色。")
    if existing_role == "owner" and actor_role != "owner":
        raise MemberPolicyError(
            403, "owner_member_requires_owner",
            "只有 owner 能修改 owner 成员的角色。")


def validate_member_removal(actor_role: str, target_principal: str,
                            *, existing_role: Optional[str]) -> None:
    """移除成员的统一校验：owner/admin 可移除普通成员，
    移除 owner 仅 owner（最后一位 owner 的保护在 store 层）。"""
    if actor_role not in MEMBER_MANAGER_ROLES:
        raise MemberPolicyError(
            403, "space_admin_required",
            "只有 Space 的 owner/admin 能管理成员。")
    if existing_role == "owner" and actor_role != "owner":
        raise MemberPolicyError(
            403, "owner_member_requires_owner",
            "只有 owner 能移除 owner 成员。")


def validate_company_delete(actor_role: str) -> None:
    """删公司仅 owner（admin 删公司拒绝，两面同口径）。"""
    if actor_role != "owner":
        raise MemberPolicyError(
            403, "company_delete_requires_owner",
            "只有 owner 能删除公司。")
