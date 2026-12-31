"""成员管理授权校验适配器（判定唯一权威在 TS 双引擎核）。

P1 第 6 项收敛口径（两面共用、取更严一侧）不变，判定本身已移入
``sidecar/src/member-policy.ts``（Rakazo organizations
canManageOrganizationMembers/canDeleteOrganization 形态，
Apache-2.0 @1cf4ae3；JARVIS 规则：加成员 actor 须 owner/admin、
target 须真实存在（存在性由调用方按各自可见口径判定后传入）、
``role:`` 前缀保留名新加拒绝、授 owner/改删既有 owner/删公司
仅 owner）。本模块只做适配：组装角色快照、经
``src/dual_engine/member_policy.py`` 调 TS 核、把拒绝裁定映射回
``MemberPolicyError``（status/code/message 不变，两面各自映射
响应形状；主面存在性拒绝仍走中性 404，不泄露账号存在性）。

Space：每次调用必须带被管理的真实 ``space_id``（信封与 params
一致、payload 跨 Space 认领被 TS 核拒绝）；成员授权无
global_legacy 桶，无 Space 即拒。sidecar 不可用时 fail-closed
抛 503 ``member_policy_unavailable``，绝不伪造放行、无 Python
回落判定。
"""
from __future__ import annotations

from typing import Any, Optional

from .roles import SPACE_ADMIN_ROLES, parse_space_role

#: 可管理成员的 actor 角色 = SPACE_ADMIN_ROLES（唯一真相 .roles，
#: B-04；TS 核 MEMBER_MANAGER_ROLES 与之由双侧测试钉等）。
MEMBER_MANAGER_ROLES = SPACE_ADMIN_ROLES


class MemberPolicyError(PermissionError):
    """成员管理授权拒绝。status/code 供网关映射，message 中文。"""

    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _core_client() -> Any:
    """The one supervised sidecar client for the member policy core."""
    from src.dual_engine.member_policy import default_client

    return default_client()


def _judge(method: str, space_id: str, params: dict[str, Any]) -> None:
    """One TS dispatch; refusal verdict -> MemberPolicyError.

    Transport/contract failure (core down, Space missing/mismatch)
    fails closed as 503 — member management is refused, never
    silently allowed.
    """
    from src.common.member_value import judged_member_space

    # Judged real Space only (member-check-d): a container/huge
    # space_id never str()-rides as a repr Space into IPC.
    space = judged_member_space(space_id)
    if not space:
        raise MemberPolicyError(
            503, "member_policy_unavailable",
            "成员管理授权判定不可用：缺少 Space 上下文，已拒绝。")
    try:
        verdict = _core_client().call(
            method, space, {**params, "space_id": space})
    except Exception as exc:
        raise MemberPolicyError(
            503, "member_policy_unavailable",
            "成员管理授权判定暂不可用，已拒绝，请稍后重试。") from exc
    if not isinstance(verdict, dict) or "allowed" not in verdict:
        raise MemberPolicyError(
            503, "member_policy_unavailable",
            "成员管理授权判定返回异常，已拒绝。")
    if verdict.get("allowed") is True:
        return
    from src.common.policy_value import text_or_empty, wire_int

    status = wire_int(verdict.get("status"))
    raise MemberPolicyError(
        status if status is not None and 400 <= status <= 599 else 403,
        text_or_empty(verdict.get("code")) or "member_policy_refused",
        text_or_empty(verdict.get("message")) or "成员管理授权拒绝。")


def _existing_role(existing_role: Optional[str]) -> Optional[str]:
    """Judged existing role (member-check-d): None = new member;
    bounded real text passes to the TS core; garbage refuses
    fail-closed — never reads as None, which would bypass the
    existing-owner guard."""
    if existing_role is None:
        return None
    # Shadow spellings reach the TS core as the true role, so
    # a shadow existing owner still hits the existing-owner
    # guard; an unknown existing role refuses fail-closed
    # instead of passing as a non-owner (role-check-b).
    judged = parse_space_role(existing_role)
    if judged is None:
        raise MemberPolicyError(
            503, "member_policy_unavailable",
            "成员管理授权判定不可用：既有角色形状异常，已拒绝。")
    return judged


def validate_member_grant(actor_role: str, target_principal: str,
                          target_role: str, *,
                          space_id: str,
                          target_exists: bool,
                          existing_role: Optional[str] = None) -> None:
    """加成员 / 改成员角色的统一校验。全部通过才返回 None。

    existing_role 为 target 当前角色（加成员时 None，改角色时传入）：
    既有 owner 只能由 owner 改动。判定在 TS 核，本函数只适配。
    """
    from src.common.policy_value import text_or_empty, true_bool

    _judge("validate_member_grant", space_id, {
        "actor_role": parse_space_role(actor_role) or "",
        "target_principal": text_or_empty(target_principal),
        "target_role": parse_space_role(target_role) or "",
        # Only a real True claims the target exists; "false" is not
        # existence (policy-check 20261226).
        "target_exists": true_bool(target_exists),
        "existing_role": _existing_role(existing_role),
    })


def validate_member_removal(actor_role: str, target_principal: str,
                            *, space_id: str,
                            existing_role: Optional[str]) -> None:
    """移除成员的统一校验：owner/admin 可移除普通成员，
    移除 owner 仅 owner（最后一位 owner 的保护在 store 层）。"""
    from src.common.policy_value import text_or_empty

    _judge("validate_member_removal", space_id, {
        "actor_role": parse_space_role(actor_role) or "",
        "target_principal": text_or_empty(target_principal),
        "existing_role": _existing_role(existing_role),
    })


def validate_company_delete(actor_role: str, *, space_id: str) -> None:
    """删公司仅 owner（admin 删公司拒绝，两面同口径）。"""
    _judge("validate_company_delete", space_id, {
        "actor_role": parse_space_role(actor_role) or "",
    })
