"""权限中心业务层（D 线第 3 步，SPEC §3）。

双轴：Permission（能不能执行，八大类逐项）与 Approval（执行前是否
请示，独立策略）分开配置、evaluate 同时返回两轴结果。
保留边界 payment/purchase/contract/spending/credential 始终须批、
审批人只能是 Hughes，auto_all（全部开放）与逐项 rules 都不能放宽。
一键全部开放只授予当前可用能力（unconnected 不计入、不伪装），
须确认范围后生效，可即时撤销/暂停，全部变更写审计。
本服务是权限唯一写面（B-05：旧 RBAC 镜像双写已归零删除）。
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional

from src.common.purge_value import (
    backfill_purge_rows, judged_retention_number)
from src.common.note_value import (
    MAX_DECISION_NOTE_CHARS, note_or_none)
from src.common.permission_value import (
    actor_or_none, agent_ids_or_empty, claim_ids_or_empty,
    description_or_none, detail_or_none, flag_is_true, flag_or_none,
    grants_or_empty, id_or_none, name_or_none, operation_or_none,
    rules_or_empty, stricter_decision, title_or_none)

from .store import (PermissionCenterStore, args_fingerprint,
                    target_summary, utc_now_iso)
from src.common.reserved_boundary import (  # noqa: E402
    RESERVED_ALIASES,
    RESERVED_OPERATIONS,
    normalize_operation,
    reserved_operation_in,
)
from src.common.require_agent import RequireAgentMixin  # noqa: E402
from src.common.state_audit import emit_avatar_event_safe  # noqa: E402

# 八大类与逐项动作（SPEC §3.1）
CATEGORIES: Dict[str, List[str]] = {
    "filesystem": ["read", "create", "edit", "move", "delete",
                   "scoped_dirs", "workspace_wide"],
    "computer_terminal": ["exec_command", "run_script", "install_software",
                          "process_manage", "dev_env", "computer_control"],
    "browser_network": ["browse", "search", "download", "upload",
                        "login_authorized", "interact", "scoped_network"],
    "development": ["git", "code_edit", "build", "test", "publish", "deploy"],
    "external_mcp": ["connect_tool", "call_tool", "manage_tool_config",
                     "use_authorized_account"],
    "agent_collaboration": ["call_agent", "dispatch_task", "receive_task",
                            "share_files", "share_results", "manage_department"],
    "communication": ["read_email", "draft_email", "send_email",
                      "read_message", "send_message", "use_channel"],
    "data_management": ["read", "modify", "export", "delete",
                        "manage_scoped_dirs"],
}

CATEGORY_LABELS = {
    "filesystem": "文件系统",
    "computer_terminal": "电脑与终端",
    "browser_network": "浏览器与网络",
    "development": "开发工具",
    "external_mcp": "MCP 与外部应用",
    "agent_collaboration": "Agent 协作",
    "communication": "邮件与消息",
    "data_management": "数据管理",
}

READONLY_ACTIONS = {"read", "browse", "search", "scoped_dirs", "read_email",
                    "read_message", "receive_task", "scoped_network"}

# 保留边界：始终须 Hughes 审批（SPEC §3.3 / 总纲 §6.2 §16）。
# P0-2：判定抽为引擎外前置闸（src/common/reserved_boundary.py 唯一
# 真相源），此处 import 并 re-export，硬边界语义逐字不变（F6）；
# 未来替换判定引擎时保留边界仍在引擎外先行判定。

RISKY_OPERATIONS = {"delete", "deploy", "publish", "send_email", "send_message",
                    "exec_command", "install_software", "export", "upload"}

# 敏感第六类「对外发送/发布」（Hughes 2026-12-18 裁定）：恒须审批，
# 任何审批档位/rules auto 都不得放行（deny 更严、仍生效）。
SENSITIVE_OPERATIONS = {"publish", "send_email", "send_message",
                        "external_send", "send", "post"}

# 设置·权限审批四档（定版文案，不改名）：档位本身后端持久化。
# B-06 后三档语义分开（evaluate 按档位真判定，不再同映射 auto_all）：
# * ask_first 先询问：高风险操作先问（ask_risky），安全操作自动；
# * run_all 全部运行：自动运行，仅不可逆的 delete/deploy 仍确认，
#   逐项 ask 规则仍生效；
# * purchase_always 购买始终问：仅购买/保留边界先问（delete 等
#   高风险自动），逐项 ask 规则仍生效；
# * never_ask 从不询问：仅保留边界先问，逐项 ask 规则被档位覆盖
#   （deny 规则仍阻断，不被覆盖）。
# 四档共同底线（fail-closed，不可放宽）：保留边界（付款/购买/合同/
# 支出/API Key）与敏感第六类（对外发送/发布）恒先问，deny 恒阻断。
# APPROVAL_TIER_MODES 只作存量 approval_mode 列的兼容映射（旧读面/
# 无档位路径），有档位时 evaluate 以档位语义为准。
APPROVAL_TIERS = ("ask_first", "run_all", "never_ask", "purchase_always")
APPROVAL_TIER_LABELS = {"ask_first": "先询问", "run_all": "全部运行",
                        "never_ask": "从不询问",
                        "purchase_always": "购买始终问"}
APPROVAL_TIER_MODES = {"ask_first": "ask_risky", "run_all": "auto_all",
                       "never_ask": "auto_all",
                       "purchase_always": "auto_all"}
# run_all 仍确认的不可逆操作（删除/部署：批错无法撤回）。
TIER_RUN_ALL_CONFIRM_OPERATIONS = {"delete", "deploy"}
APPROVAL_TIER_SEMANTICS = {
    "ask_first": "高风险操作先询问，安全操作自动；敏感类与保留边界恒问",
    "run_all": "自动运行，仅删除/部署仍确认；敏感类与保留边界恒问",
    "never_ask": "从不询问（逐项请示规则被覆盖）；敏感类与保留边界恒问",
    "purchase_always": "仅购买始终问，其余自动；敏感类与保留边界恒问",
}


def union_operation(operation_type: Optional[str],
                    action: Optional[str]) -> str:
    """并集判定：声明 operation 与动作取更严者，只许升级不许降级。

    复合写法（make_payment / payment.execute）经保留词元扫描
    归一到保留规范名；声明 read 但动作本身带保留语义时同样
    升级。args/调用方声明是不可信输入，自报 read 不是免批凭据。
    """
    hit = reserved_operation_in(operation_type, action)
    if hit:
        return hit
    return normalize_operation(operation_type or action)


APPROVAL_MODES = ("ask_all", "ask_risky", "auto_all")
PERMISSION_MODES = ("inherit_global", "all_open", "readonly", "custom", "template")


class PermissionCenterError(Exception):
    code = "permission_center_error"

    def __init__(self, message: str = "", code: Optional[str] = None) -> None:
        super().__init__(message)
        if code:
            self.code = code

    def to_envelope(self) -> Dict[str, Any]:
        return {"error": {"code": self.code, "message": str(self)}}


class PermissionValidationError(PermissionCenterError):
    code = "validation_error"


class PermissionNotFoundError(PermissionCenterError):
    code = "not_found"


class PermissionConflictError(PermissionCenterError):
    code = "conflict"


class ConfirmationRequiredError(PermissionCenterError):
    code = "confirmation_required"


def _uuid() -> str:
    return str(uuid.uuid4())


# Temporary-grant expiry ceiling: ten years (the validity
# authority ceiling); beyond it a "temporary" grant is
# malformed, never permanent (expiry-check-e).
_MAX_TEMPORARY_EXPIRY_SECONDS = 10 * 365 * 86400.0


def validate_expires_at(expires_at: Optional[str]) -> Optional[str]:
    """临时授权到期校验（fail-closed）：须带时区的 ISO8601 且在未来，
    规范化为 UTC isoformat 落库。畸形/无时区/过去一律拒绝——旧口径
    原样落库后按字符串比较，'9999' 之类畸形值永不过期（fail-open）。
    Expiry-check-e: exact str only (evil subclass/container
    hooks forged or echoed the stamp), bounded ten years ahead.
    """
    if expires_at is None:
        return None
    if type(expires_at) is not str or not expires_at.strip():
        raise PermissionValidationError(
            "expires_at 不能为空字符串（不设到期请传 null）")
    from src.common.expiry_value import iso_expiry_or_none
    parsed = iso_expiry_or_none(
        expires_at, _MAX_TEMPORARY_EXPIRY_SECONDS)
    if parsed is None:
        raise PermissionValidationError(
            "expires_at 不是合法带时区 ISO8601 时间或超出临时授权上限")
    if parsed <= datetime.now(timezone.utc):
        raise PermissionValidationError("expires_at 必须在未来（临时授权不能设已过期）")
    return parsed.isoformat()


def _binding_expired(binding: Optional[Dict[str, Any]]) -> bool:
    """存量行到期判定：畸形 expires_at 视为已过期（fail-closed），
    不让历史脏数据把临时授权变永久。"""
    if not binding:
        return False
    if type(binding) is not dict:
        return True
    if not binding.get("expires_at"):
        return False
    # 结辩：True 在此函数是「已过期」，畸形 expires_at 按已过期处理是
    # fail-closed（临时授权作废），不是谎报成功（与 net_guard 同口径）。
    from src.common.expiry_value import iso_expiry_or_none
    parsed = iso_expiry_or_none(
        binding.get("expires_at"), _MAX_TEMPORARY_EXPIRY_SECONDS)
    if parsed is None:
        return True
    return parsed <= datetime.now(timezone.utc)


def empty_grants() -> Dict[str, Dict[str, str]]:
    return {cat: {act: "denied" for act in acts} for cat, acts in CATEGORIES.items()}


def validate_grants(grants: Any) -> Dict[str, Dict[str, str]]:
    """校验并补全 grants：未知类别/动作拒绝，缺项补 denied。

    Exact containers/strings only: a dict subclass items()
    hook fabricated a granted row on the write face, and the
    unknown-category error echoed the garbage/secret key
    (permission-check-e 20261228).
    """
    if grants is None:
        return empty_grants()
    if type(grants) is not dict or len(grants) > 64:
        raise PermissionValidationError("grants 必须是对象")
    out = empty_grants()
    for cat, acts in dict.items(grants):
        if type(cat) is not str or cat not in CATEGORIES:
            raise PermissionValidationError("未知权限类别")
        if type(acts) is not dict or len(acts) > 64:
            raise PermissionValidationError("类别 grants 必须是对象")
        for act, state in dict.items(acts):
            if type(act) is not str or act not in CATEGORIES[cat]:
                raise PermissionValidationError("类别未知动作")
            if type(state) is not str \
                    or state not in ("granted", "denied"):
                raise PermissionValidationError(
                    "权限状态只能 granted|denied")
            out[cat][act] = state
    return out


def validate_rules(rules: Any) -> Dict[str, str]:
    if rules is None:
        return {}
    # Exact containers/strings only, bounded, no garbage echo:
    # a dict subclass fabricated a delete:auto rule
    # (permission-check-e 20261228).
    if type(rules) is not dict or len(rules) > 256:
        raise PermissionValidationError("rules 必须是对象")
    out: Dict[str, str] = {}
    for op, decision in dict.items(rules):
        if type(decision) is not str \
                or decision not in ("auto", "ask", "deny"):
            raise PermissionValidationError(
                "审批规则只能 auto|ask|deny")
        judged = operation_or_none(op)
        if judged is None:
            raise PermissionValidationError("审批规则操作名无效")
        nop = RESERVED_ALIASES.get(judged, judged)
        if nop in RESERVED_OPERATIONS and decision == "auto":
            raise PermissionValidationError(
                f"保留边界 {nop} 不可设为免批（付款/购买/合同/支出/API Key 始终须 Hughes 审批）")
        if nop in SENSITIVE_OPERATIONS and decision == "auto":
            raise PermissionValidationError(
                f"敏感类 {nop} 不可设为免批（对外发送/发布始终须先批准）")
        # Duplicate normalised keys keep the stricter decision:
        # {"delete": "deny", "DELETE": "auto"} must not downgrade.
        if nop in out:
            out[nop] = stricter_decision(out[nop], decision)
        else:
            out[nop] = decision
    return out


def _clean_grants(grants: Any) -> Dict[str, Dict[str, str]]:
    """Stored grants read face (fail-closed, never crash)."""
    return grants_or_empty(grants, CATEGORIES)


def _clean_rules(rules: Any) -> Dict[str, str]:
    """Stored rules read face (deny survives case drift/dupes)."""
    return rules_or_empty(rules, reserved=RESERVED_OPERATIONS,
                          sensitive=SENSITIVE_OPERATIONS,
                          aliases=RESERVED_ALIASES)


class PermissionCenterService(RequireAgentMixin):
    _agent_not_found_error = PermissionNotFoundError

    def __init__(self, store: Optional[PermissionCenterStore] = None,
                 availability: Optional[Dict[str, bool]] = None,
                 push_notifier: Optional[Callable[[Dict[str, Any]], None]] = None,
                 agent_exists: Optional[Callable[[str], bool]] = None,
                 ) -> None:
        self.store = store or PermissionCenterStore()
        # 权威 Agent ID 校验（W1）：权限/审批/暂停写入前查 workbench
        # bots 表（或固定 jarvis）。None = 默认注册表（只读）；
        # 测试注入指向临时库的注册表。
        self._agent_exists = agent_exists
        # 类别可用性：工具未接入 = unconnected。默认全部可用，
        # 部署侧可按实际连接情况注入（如无 MCP 时 external_mcp=False）。
        self.availability = {cat: True for cat in CATEGORIES}
        if isinstance(availability, dict):
            for cat, ok in availability.items():
                if cat in self.availability:
                    # Only canonical True is available; "false"
                    # must not read as a connected capability.
                    self.availability[cat] = flag_is_true(ok)
        self._push_notifier = push_notifier

    # -- helpers ------------------------------------------------------------

    def agent_exists(self, agent_id: str) -> bool:
        """员工是否在权威注册表（workbench bots / 固定 jarvis）。"""
        from src.workbench.agent_registry import default_agent_exists

        if not isinstance(agent_id, str):
            return False
        value = agent_id.strip()
        if not value:
            return False
        if self._agent_exists is not None:
            return flag_is_true(self._agent_exists(value))
        return flag_is_true(default_agent_exists(value))

    def configuration_state(self, agent_id: str) -> Dict[str, bool]:
        """双轴各自是否已配置（Runtime 兼容语义判据，W1）。

        - permission_configured：员工权限绑定行存在（含显式
          inherit_global/暂停行），或全局默认 grants 有任一 granted；
        - approval_configured：员工审批绑定行存在，或全局审批
          rules 非空，或全局审批 mode 非默认 ask_risky。
        未配置轴的默认值（grants 全 denied / ask_risky）是
        「未表态」而非「拒绝一切」：Runtime 对未配置轴兼容放行
        非保留操作（见 runtime_gate），避免一接闸就锁死现有功能；
        已配置轴严格按 evaluate 双轴结果拦截/请示。
        """
        g = self.store.get_global_default()
        grants = _clean_grants(g.get("permission_grants"))
        permission_configured = (
            self.store.get_agent_permission(agent_id) is not None
            or any(state == "granted"
                   for acts in grants.values()
                   for state in acts.values())
        )
        approval_configured = (
            self.store.get_agent_approval(agent_id) is not None
            or bool(_clean_rules(g.get("approval_rules")))
            or g.get("approval_mode", "ask_risky") != "ask_risky"
            or g.get("approval_tier") in APPROVAL_TIERS
        )
        return {
            "permission_configured": bool(permission_configured),
            "approval_configured": bool(approval_configured),
            "configured": bool(permission_configured or approval_configured),
        }

    def is_configured(self, agent_id: str) -> bool:
        return self.configuration_state(agent_id)["configured"]

    @staticmethod
    def _resolve_actor(actor: Optional[str]) -> str:
        """真实操作者优先；确无上下文才 system（审计 detail 标注
        actor_source，绝不冒充 hughes）。"""
        return actor_or_none(actor) or "system"

    def _audit(self, actor: Optional[str], agent_id: Optional[str],
               kind: str, detail: Dict[str, Any]) -> None:
        resolved = self._resolve_actor(actor)
        detail = dict(detail) if isinstance(detail, dict) else {}
        if resolved == "system" and actor_or_none(actor) is None:
            detail.setdefault("actor_source", "system_default_no_context")
        self.store.append_audit(_uuid(), resolved, agent_id, kind, detail)

    def _grants_with_state(self, grants: Dict[str, Dict[str, str]]
                           ) -> Dict[str, Dict[str, str]]:
        """叠加 unconnected：不可用类别整类显示 unconnected，不伪装授权。"""
        out: Dict[str, Dict[str, str]] = {}
        for cat, acts in grants.items():
            if not self.availability.get(cat, True):
                out[cat] = {act: "unconnected" for act in acts}
            else:
                out[cat] = dict(acts)
        return out

    def _count_granted(self, grants: Dict[str, Dict[str, str]]) -> Dict[str, int]:
        granted = available = total = 0
        for cat, acts in grants.items():
            for state in acts.values():
                total += 1
                if self.availability.get(cat, True):
                    available += 1
                    if state == "granted":
                        granted += 1
        return {"granted": granted, "available": available, "total": total}

    def _all_open_grants(self) -> Dict[str, Dict[str, str]]:
        return {cat: {act: ("granted" if self.availability.get(cat, True)
                            else "denied") for act in acts}
                for cat, acts in CATEGORIES.items()}

    def _readonly_grants(self) -> Dict[str, Dict[str, str]]:
        return {cat: {act: ("granted" if act in READONLY_ACTIONS
                            and self.availability.get(cat, True) else "denied")
                      for act in acts}
                for cat, acts in CATEGORIES.items()}

    # -- profiles / policies CRUD --------------------------------------------

    def create_profile(self, name: str, grants: Any = None,
                       description: str = "", is_template: bool = True,
                       actor: Optional[str] = None) -> Dict[str, Any]:
        judged_name = name_or_none(name)
        if judged_name is None:
            raise PermissionValidationError("name 必填（单行，≤128 字）")
        judged_desc = description_or_none(description)
        if judged_desc is None:
            raise PermissionValidationError("description 无效（≤2000 字）")
        judged_template = flag_or_none(is_template)
        if judged_template is None:
            raise PermissionValidationError("is_template 只能 true|false")
        now = utc_now_iso()
        row = self.store.upsert_profile({
            "profile_id": _uuid(), "name": judged_name,
            "description": judged_desc, "grants": validate_grants(grants),
            "is_template": judged_template,
            "created_at": now, "updated_at": now})
        self._audit(actor, None, "profile_created",
                    {"profile_id": row["profile_id"], "name": row["name"]})
        return self._profile_view(row)

    def update_profile(self, profile_id: str, name: Optional[str] = None,
                       grants: Any = None, description: Optional[str] = None,
                       actor: Optional[str] = None) -> Dict[str, Any]:
        row = self.store.get_profile(profile_id)
        if not row:
            raise PermissionNotFoundError(f"permission profile 不存在: {profile_id}")
        if name is not None:
            judged_name = name_or_none(name)
            if judged_name is None:
                raise PermissionValidationError("name 必填（单行，≤128 字）")
            row["name"] = judged_name
        if grants is not None:
            row["grants"] = validate_grants(grants)
        if description is not None:
            judged_desc = description_or_none(description)
            if judged_desc is None:
                raise PermissionValidationError("description 无效（≤2000 字）")
            row["description"] = judged_desc
        row["updated_at"] = utc_now_iso()
        row = self.store.upsert_profile(row)
        self._audit(actor, None, "profile_updated", {"profile_id": profile_id})
        return self._profile_view(row)

    def _profile_view(self, row: Dict[str, Any]) -> Dict[str, Any]:
        view = dict(row)
        grants = _clean_grants(row.get("grants"))
        view["grants"] = self._grants_with_state(grants)
        view["counts"] = self._count_granted(grants)
        return view

    def list_profiles(self) -> List[Dict[str, Any]]:
        return [self._profile_view(r) for r in self.store.list_profiles()]

    def delete_profile(self, profile_id: str, actor: Optional[str] = None) -> bool:
        if not self.store.delete_profile(profile_id):
            if self.store.get_profile(profile_id):
                refs = self.store.count_profile_references(profile_id)
                raise PermissionConflictError(
                    f"permission profile 仍被 {refs} 个员工引用，"
                    "先解绑或改绑再删除")
            raise PermissionNotFoundError(f"permission profile 不存在: {profile_id}")
        self._audit(actor, None, "profile_deleted", {"profile_id": profile_id})
        return True

    def create_policy(self, name: str, mode: str = "ask_risky",
                      rules: Any = None, description: str = "",
                      actor: Optional[str] = None) -> Dict[str, Any]:
        if mode not in APPROVAL_MODES:
            raise PermissionValidationError(f"approval mode 只能 {APPROVAL_MODES}")
        judged_name = name_or_none(name)
        if judged_name is None:
            raise PermissionValidationError("name 必填（单行，≤128 字）")
        judged_desc = description_or_none(description)
        if judged_desc is None:
            raise PermissionValidationError("description 无效（≤2000 字）")
        now = utc_now_iso()
        row = self.store.upsert_policy({
            "policy_id": _uuid(), "name": judged_name,
            "description": judged_desc,
            "mode": mode, "rules": validate_rules(rules),
            "created_at": now, "updated_at": now})
        self._audit(actor, None, "approval_policy_created",
                    {"policy_id": row["policy_id"], "mode": mode})
        return self._policy_view(row)

    def update_policy(self, policy_id: str, name: Optional[str] = None,
                      mode: Optional[str] = None, rules: Any = None,
                      description: Optional[str] = None,
                      actor: Optional[str] = None) -> Dict[str, Any]:
        row = self.store.get_policy(policy_id)
        if not row:
            raise PermissionNotFoundError(f"approval policy 不存在: {policy_id}")
        if mode is not None:
            if mode not in APPROVAL_MODES:
                raise PermissionValidationError(f"approval mode 只能 {APPROVAL_MODES}")
            row["mode"] = mode
        if rules is not None:
            row["rules"] = validate_rules(rules)
        if name is not None:
            judged_name = name_or_none(name)
            if judged_name is None:
                raise PermissionValidationError("name 必填（单行，≤128 字）")
            row["name"] = judged_name
        if description is not None:
            judged_desc = description_or_none(description)
            if judged_desc is None:
                raise PermissionValidationError("description 无效（≤2000 字）")
            row["description"] = judged_desc
        row["updated_at"] = utc_now_iso()
        row = self.store.upsert_policy(row)
        self._audit(actor, None, "approval_policy_updated", {"policy_id": policy_id})
        return self._policy_view(row)

    @staticmethod
    def _policy_view(row: Dict[str, Any]) -> Dict[str, Any]:
        view = dict(row)
        if view.get("mode") not in APPROVAL_MODES:
            view["mode"] = "ask_risky"
        view["rules"] = _clean_rules(row.get("rules"))
        view["reserved_operations"] = sorted(RESERVED_OPERATIONS)
        view["reserved_note"] = "付款/购买/合同/支出/API Key 始终须 Hughes 审批，不随全部开放取消"
        return view

    def list_policies(self) -> List[Dict[str, Any]]:
        return [self._policy_view(r) for r in self.store.list_policies()]

    def delete_policy(self, policy_id: str, actor: Optional[str] = None) -> bool:
        if not self.store.delete_policy(policy_id):
            if self.store.get_policy(policy_id):
                refs = self.store.count_policy_references(policy_id)
                raise PermissionConflictError(
                    f"approval policy 仍被 {refs} 个员工引用，"
                    "先解绑或改绑再删除")
            raise PermissionNotFoundError(f"approval policy 不存在: {policy_id}")
        self._audit(actor, None, "approval_policy_deleted", {"policy_id": policy_id})
        return True

    # -- global defaults ------------------------------------------------------

    def get_global_default(self) -> Dict[str, Any]:
        g = self.store.get_global_default()
        grants = _clean_grants(g.get("permission_grants"))
        tier = g.get("approval_tier")
        if tier not in APPROVAL_TIERS:
            tier = None
        mode = g.get("approval_mode", "ask_risky")
        if mode not in APPROVAL_MODES:
            mode = "ask_risky"
        return {
            "permission_grants": self._grants_with_state(grants),
            "approval_mode": mode,
            # 未设档时回默认档 ask_first（与既有默认 ask_risky 同义），
            # approval_tier_set=False 供前端迁移旧本地偏好判据。
            "approval_tier": tier or "ask_first",
            "approval_tier_label": APPROVAL_TIER_LABELS[tier or "ask_first"],
            "approval_tier_semantics": APPROVAL_TIER_SEMANTICS[
                tier or "ask_first"],
            "approval_tier_set": tier is not None,
            "approval_rules": _clean_rules(g.get("approval_rules")),
            "counts": self._count_granted(grants),
            "reserved_operations": sorted(RESERVED_OPERATIONS),
            "sensitive_operations": sorted(SENSITIVE_OPERATIONS),
        }

    def set_global_default(self, grants: Any = None,
                           approval_mode: Optional[str] = None,
                           approval_rules: Any = None,
                           approval_tier: Optional[str] = None,
                           actor: Optional[str] = None) -> Dict[str, Any]:
        cur = self.store.get_global_default()
        new_grants = (validate_grants(grants) if grants is not None
                      else _clean_grants(cur.get("permission_grants")))
        tier = approval_tier if approval_tier is not None \
            else cur.get("approval_tier")
        if approval_tier is None and tier not in APPROVAL_TIERS:
            tier = None
        if tier is not None and tier not in APPROVAL_TIERS:
            raise PermissionValidationError(f"approval tier 只能 {APPROVAL_TIERS}")
        if approval_tier is not None:
            # 设档即定执行模式；同时显式给 mode 时须与档位一致，
            # 不许双源互相矛盾。
            mode = APPROVAL_TIER_MODES[approval_tier]
            if approval_mode is not None and approval_mode != mode:
                raise PermissionValidationError(
                    "approval_mode 与 approval_tier 不一致，以档位为准请勿双写")
        else:
            cur_mode = cur.get("approval_mode", "ask_risky")
            if cur_mode not in APPROVAL_MODES:
                cur_mode = "ask_risky"
            mode = approval_mode or cur_mode
            if approval_mode is not None and tier is not None \
                    and APPROVAL_TIER_MODES.get(tier) != mode:
                # 直接改 mode 使档位失效：清档，避免档位与执行脱节。
                tier = None
        if mode not in APPROVAL_MODES:
            raise PermissionValidationError(f"approval mode 只能 {APPROVAL_MODES}")
        rules = (validate_rules(approval_rules) if approval_rules is not None
                 else _clean_rules(cur.get("approval_rules")))
        self.store.set_global_default(new_grants, mode, rules,
                                      approval_tier=tier)
        self._audit(actor, None, "global_default_updated",
                    {"approval_mode": mode, "approval_tier": tier,
                     "counts": self._count_granted(new_grants)})
        return self.get_global_default()

    # -- agent permission -------------------------------------------------------

    def _resolve_grants(self, binding: Optional[Dict[str, Any]]
                        ) -> Dict[str, Dict[str, str]]:
        if binding is None or binding.get("mode") == "inherit_global":
            g = self.store.get_global_default()
            return _clean_grants(g.get("permission_grants"))
        if binding.get("mode") == "all_open":
            return self._all_open_grants()
        if binding.get("mode") == "readonly":
            return self._readonly_grants()
        if binding.get("mode") == "template" and binding.get("profile_id"):
            profile = self.store.get_profile(binding["profile_id"])
            if profile:
                base = _clean_grants(profile.get("grants"))
                # 模板后逐项微调：binding.grants 覆盖模板（存量
                # 微调只认精确 granted/denied，其余不覆盖）
                overrides = binding.get("grants")
                if isinstance(overrides, dict):
                    for cat, acts in overrides.items():
                        if cat in base and isinstance(acts, dict):
                            for act, state in acts.items():
                                if act in base[cat] and state in (
                                        "granted", "denied"):
                                    base[cat][act] = state
                return base
        return _clean_grants(binding.get("grants"))

    def get_agent_permission(self, agent_id: str) -> Dict[str, Any]:
        binding = self.store.get_agent_permission(agent_id)
        grants = self._resolve_grants(binding)
        expired = _binding_expired(binding)
        return {
            "agent_id": agent_id,
            "agent_exists": self.agent_exists(agent_id),
            "configured": self.is_configured(agent_id),
            "mode": binding["mode"] if binding else "inherit_global",
            "profile_id": binding.get("profile_id") if binding else None,
            "grants": self._grants_with_state(grants),
            "counts": self._count_granted(grants),
            "paused": bool(binding and binding.get("paused")),
            "granted_by": binding.get("granted_by") if binding else None,
            "granted_at": binding.get("granted_at") if binding else None,
            "expires_at": binding.get("expires_at") if binding else None,
            "expired": expired,
            "scope_summary": binding.get("scope_summary", "") if binding else "",
            "categories": {cat: {"label": CATEGORY_LABELS[cat], "actions": acts,
                                 "available": self.availability.get(cat, True)}
                           for cat, acts in CATEGORIES.items()},
        }

    def list_agent_permissions(self, agent_ids=None) -> List[Dict[str, Any]]:
        """已配置员工的权限列表（realfix2-B）；agent_ids 给定时只留
        这些员工（Space 过滤在 API 层解析）。未配置员工不在列表
        （其权限为 inherit_global，单查端点仍可查）。"""
        rows = self.store.list_agent_permissions()
        if agent_ids is not None:
            # A bare string is ONE agent id, never its characters.
            keep = agent_ids_or_empty(agent_ids)
            rows = [r for r in rows if r.get("agent_id") in keep]
        return [self.get_agent_permission(r["agent_id"]) for r in rows
                if isinstance(r.get("agent_id"), str)]

    def set_agent_permission(self, agent_id: str, mode: str,
                             profile_id: Optional[str] = None,
                             grants: Any = None,
                             expires_at: Optional[str] = None,
                             actor: Optional[str] = None) -> Dict[str, Any]:
        if mode not in PERMISSION_MODES:
            raise PermissionValidationError(f"permission mode 只能 {PERMISSION_MODES}")
        if profile_id is not None:
            profile_id = id_or_none(profile_id)
            if profile_id is None:
                raise PermissionValidationError("profile_id 无效")
        if mode == "template":
            if not profile_id or not self.store.get_profile(profile_id):
                raise PermissionValidationError("template 模式须提供存在的 profile_id")
        agent_id = self._require_agent(agent_id)
        cur = self.store.get_agent_permission(agent_id)
        row = {
            "agent_id": agent_id, "mode": mode, "profile_id": profile_id,
            "grants": validate_grants(grants) if grants is not None else {},
            "paused": bool(cur and cur.get("paused")),
            "granted_by": self._resolve_actor(actor), "granted_at": utc_now_iso(),
            "expires_at": validate_expires_at(expires_at),
            "scope_summary": self._scope_summary(mode),
            "updated_at": utc_now_iso(),
        }
        self.store.upsert_agent_permission(row)
        resolved = self._resolve_grants(row)
        self._audit(actor, agent_id, "permission_set",
                    {"mode": mode, "profile_id": profile_id,
                     "counts": self._count_granted(resolved)})
        return self.get_agent_permission(agent_id)

    def _scope_summary(self, mode: str) -> str:
        counts = self._count_granted(self._all_open_grants())
        if mode == "all_open":
            return (f"开放该员工全部可用权限（{counts['available']} 项可用，"
                    f"未连接能力不计入）；保留边界付款/购买/合同/支出/API Key "
                    f"仍须 Hughes 审批；可随时暂停/撤销")
        return f"权限模式 {mode}"

    def grant_all(self, agent_id: str, confirm: bool = False,
                  expires_at: Optional[str] = None,
                  actor: Optional[str] = None) -> Dict[str, Any]:
        """一键全部开放：未确认只返回范围预览，不生效。"""
        # Only canonical True confirms; "false"/1 stay a preview.
        confirm = flag_or_none(confirm) is True
        agent_id = self._require_agent(agent_id)
        grants = self._all_open_grants()
        counts = self._count_granted(grants)
        preview = {
            "agent_id": agent_id,
            "scope_summary": self._scope_summary("all_open"),
            "counts": counts,
            "unconnected_categories": [c for c in CATEGORIES
                                       if not self.availability.get(c, True)],
            "reserved_operations": sorted(RESERVED_OPERATIONS),
            "requires_confirmation": not confirm,
        }
        if not confirm:
            return preview
        result = self.set_agent_permission(
            agent_id, "all_open", expires_at=expires_at, actor=actor)
        self._audit(actor, agent_id, "permission_grant_all", {"counts": counts})
        result["grant_all"] = preview
        return result

    def revoke_all(self, agent_id: str, actor: Optional[str] = None) -> Dict[str, Any]:
        agent_id = self._require_agent(agent_id)
        cur = self.store.get_agent_permission(agent_id)
        row = {
            "agent_id": agent_id, "mode": "custom", "profile_id": None,
            "grants": empty_grants(),
            "paused": bool(cur and cur.get("paused")),
            "granted_by": self._resolve_actor(actor), "granted_at": utc_now_iso(),
            "expires_at": None, "scope_summary": "已撤销全部权限",
            "updated_at": utc_now_iso(),
        }
        self.store.upsert_agent_permission(row)
        self._audit(actor, agent_id, "permission_revoke_all", {})
        return self.get_agent_permission(agent_id)

    def set_paused(self, agent_id: str, paused: bool,
                   actor: Optional[str] = None) -> Dict[str, Any]:
        judged_paused = flag_or_none(paused)
        if judged_paused is None:
            raise PermissionValidationError("paused 只能 true|false")
        paused = judged_paused
        agent_id = self._require_agent(agent_id)
        cur = self.store.get_agent_permission(agent_id)
        if cur is None:
            cur = {"agent_id": agent_id, "mode": "inherit_global",
                   "profile_id": None, "grants": {}, "paused": False,
                   "granted_by": None, "granted_at": None, "expires_at": None,
                   "scope_summary": "", "updated_at": utc_now_iso()}
        cur["paused"] = paused
        cur["updated_at"] = utc_now_iso()
        self.store.upsert_agent_permission(cur)
        self._audit(actor, agent_id,
                    "agent_paused" if paused else "agent_resumed", {})
        # 真实暂停/恢复源 -> 11 状态 paused（W1 接通）。
        emit_avatar_event_safe(
            agent_id, "agent.paused" if paused else "agent.resumed",
            {"source": "permission_center.set_paused"})
        return self.get_agent_permission(agent_id)

    # -- agent approval ---------------------------------------------------------

    def _resolve_approval(self, agent_id: str) -> Dict[str, Any]:
        binding = self.store.get_agent_approval(agent_id)
        if binding is None or binding.get("mode") == "inherit_global":
            g = self.store.get_global_default()
            mode = g.get("approval_mode", "ask_risky")
            tier = g.get("approval_tier")
            return {"mode": mode if mode in APPROVAL_MODES else "ask_risky",
                    "rules": _clean_rules(g.get("approval_rules")),
                    "tier": tier if tier in APPROVAL_TIERS else None,
                    "source": "global_default", "policy_id": None}
        if binding.get("mode") == "policy" and binding.get("policy_id"):
            policy = self.store.get_policy(binding["policy_id"])
            if policy:
                mode = policy.get("mode")
                return {"mode": mode if mode in APPROVAL_MODES
                        else "ask_risky",
                        "rules": _clean_rules(policy.get("rules")),
                        "source": "policy", "policy_id": policy["policy_id"]}
        mode = binding.get("policy_mode")
        return {"mode": mode if mode in APPROVAL_MODES else "ask_risky",
                "rules": _clean_rules(binding.get("rules")),
                "source": "custom", "policy_id": None}

    def get_agent_approval(self, agent_id: str) -> Dict[str, Any]:
        resolved = self._resolve_approval(agent_id)
        binding = self.store.get_agent_approval(agent_id)
        return {
            "agent_id": agent_id,
            "agent_exists": self.agent_exists(agent_id),
            "binding_mode": binding["mode"] if binding else "inherit_global",
            "policy_id": resolved["policy_id"],
            "mode": resolved["mode"],
            "approval_tier": resolved.get("tier"),
            "rules": resolved["rules"],
            "source": resolved["source"],
            "reserved_operations": sorted(RESERVED_OPERATIONS),
            "sensitive_operations": sorted(SENSITIVE_OPERATIONS),
            "reserved_note": "付款/购买/合同/支出/API Key 始终须 Hughes 审批，"
                             "全部开放（auto_all）不取消保留边界",
        }

    def set_agent_approval(self, agent_id: str, mode: Optional[str] = None,
                           policy_id: Optional[str] = None,
                           rules: Any = None,
                           actor: Optional[str] = None) -> Dict[str, Any]:
        if policy_id is not None:
            policy_id = id_or_none(policy_id)
            if policy_id is None:
                raise PermissionValidationError("policy_id 无效")
        if policy_id:
            if not self.store.get_policy(policy_id):
                raise PermissionValidationError(f"approval policy 不存在: {policy_id}")
            row = {"agent_id": agent_id, "mode": "policy", "policy_id": policy_id,
                   "policy_mode": None, "rules": {},
                   "granted_by": self._resolve_actor(actor), "granted_at": utc_now_iso(),
                   "updated_at": utc_now_iso()}
        elif mode == "inherit_global":
            row = {"agent_id": agent_id, "mode": "inherit_global",
                   "policy_id": None, "policy_mode": None, "rules": {},
                   "granted_by": self._resolve_actor(actor), "granted_at": utc_now_iso(),
                   "updated_at": utc_now_iso()}
        else:
            if mode not in APPROVAL_MODES:
                raise PermissionValidationError(f"approval mode 只能 {APPROVAL_MODES}")
            row = {"agent_id": agent_id, "mode": "custom", "policy_id": None,
                   "policy_mode": mode, "rules": validate_rules(rules),
                   "granted_by": self._resolve_actor(actor), "granted_at": utc_now_iso(),
                   "updated_at": utc_now_iso()}
        agent_id = self._require_agent(agent_id)
        row["agent_id"] = agent_id
        self.store.upsert_agent_approval(row)
        self._audit(actor, agent_id, "approval_policy_set",
                    {"binding_mode": row["mode"], "policy_id": policy_id,
                     "mode": mode})
        return self.get_agent_approval(agent_id)

    # -- evaluate (runtime gate) --------------------------------------------------

    def evaluate(self, agent_id: str, category: str, action: str,
                 operation_type: Optional[str] = None,
                 resource: Optional[str] = None,
                 create_request: bool = False,
                 session_id: Optional[str] = None,
                 title: Optional[str] = None,
                 actor: Optional[str] = None) -> Dict[str, Any]:
        """执行前双轴评估。Runtime 在工具执行前调用，真实拦截/放行。"""
        if type(category) is not str or category not in CATEGORIES:
            raise PermissionValidationError("未知权限类别")
        if type(action) is not str or action not in CATEGORIES[category]:
            raise PermissionValidationError("类别未知动作")
        if operation_type is not None and operation_or_none(
                operation_type) is None:
            raise PermissionValidationError("operation_type 无效")
        if resource is not None and id_or_none(resource) is None \
                and not (isinstance(resource, str)
                         and len(resource) <= 512
                         and "\n" not in resource and "\x00" not in resource):
            raise PermissionValidationError("resource 无效")
        if session_id is not None and id_or_none(session_id) is None:
            raise PermissionValidationError("session_id 无效")
        if title is not None and title_or_none(title) is None:
            raise PermissionValidationError("title 无效")
        create_request = flag_or_none(create_request) is True
        op = union_operation(operation_type, action)
        reserved = op in RESERVED_OPERATIONS
        agent_id = agent_id.strip() if isinstance(agent_id, str) else ""
        exists = self.agent_exists(agent_id)
        binding = self.store.get_agent_permission(agent_id)
        paused = bool(binding and binding.get("paused"))
        expired = _binding_expired(binding)
        grants = self._resolve_grants(binding)

        if not exists:
            capability_state = "denied"
            allowed = False
            reason = f"员工不存在: {agent_id}（不在 workbench bots 注册表）"
        elif not self.availability.get(category, True):
            capability_state = "unconnected"
            allowed = False
            reason = f"{CATEGORY_LABELS[category]} 未连接，能力不可用"
        elif paused:
            capability_state = "denied"
            allowed = False
            reason = "员工已暂停"
        elif expired:
            capability_state = "denied"
            allowed = False
            reason = "临时授权已过期"
        elif grants[category][action] == "granted":
            capability_state = "granted"
            allowed = True
            reason = None
        else:
            capability_state = "denied"
            allowed = False
            reason = f"未授予 {CATEGORY_LABELS[category]}.{action}"

        # 审批轴（与权限独立）
        approval = self._resolve_approval(agent_id)
        rule = approval["rules"].get(op)
        approval_denied = rule == "deny" and not reserved
        if reserved:
            requires_approval = True
            approval_reason = "保留边界（付款/购买/合同/支出/接口密钥），须 Hughes 审批"
        elif rule == "deny":
            allowed = False
            capability_state = "denied" if capability_state == "granted" else capability_state
            requires_approval = False
            approval_reason = f"审批策略禁止操作 {op}"
            reason = approval_reason
        elif op in SENSITIVE_OPERATIONS or action in SENSITIVE_OPERATIONS:
            # 敏感第六类恒先问：任何档位与存量 rules auto
            # 都不得放行（写入侧已拒 auto，此处防存量绕过）。
            requires_approval = True
            approval_reason = "敏感类（对外发送/发布），始终须先批准"
        elif approval.get("tier") == "never_ask":
            # 从不询问：逐项 ask 规则被档位覆盖（deny 已在上方阻断，
            # 保留/敏感已在上方恒问，本分支只剩普通/高风险操作）。
            requires_approval = False
            approval_reason = None
        elif approval.get("tier") == "run_all" and (
                op in TIER_RUN_ALL_CONFIRM_OPERATIONS
                or action in TIER_RUN_ALL_CONFIRM_OPERATIONS):
            # 全部运行：仅不可逆的 delete/deploy 仍确认，档位确认
            # 优先于逐项 auto 规则（fail-closed）。
            requires_approval = True
            approval_reason = "审批档位「全部运行」：删除/部署仍须确认"
        elif rule == "ask":
            requires_approval = True
            approval_reason = f"审批策略要求请示操作 {op}"
        elif rule == "auto":
            requires_approval = False
            approval_reason = None
        elif approval["mode"] == "ask_all":
            requires_approval = True
            approval_reason = "审批策略：全部请示"
        elif approval["mode"] == "auto_all":
            requires_approval = False
            approval_reason = None
        else:  # ask_risky
            requires_approval = op in RISKY_OPERATIONS or action in RISKY_OPERATIONS
            approval_reason = "审批策略：高风险操作请示" if requires_approval else None

        if not allowed:
            requires_approval = requires_approval and reserved
        result: Dict[str, Any] = {
            "agent_id": agent_id, "agent_exists": exists,
            **(self.configuration_state(agent_id) if exists else {
                "permission_configured": False,
                "approval_configured": False, "configured": False}),
            "category": category, "action": action,
            "operation_type": op, "resource": resource,
            "allowed": allowed,
            "requires_approval": bool(requires_approval),
            "approval_reason": approval_reason,
            "capability_state": capability_state,
            "reserved_boundary": reserved,
            "sensitive_boundary": bool(
                op in SENSITIVE_OPERATIONS
                or action in SENSITIVE_OPERATIONS),
            "approval_denied": approval_denied,
            "approver": "hughes" if requires_approval else None,
            "reason": reason,
            "approval_mode": approval["mode"],
            "approval_tier": approval.get("tier"),
        }
        self._audit(actor or f"bot:{agent_id}", agent_id, "evaluate",
                    {"category": category, "action": action, "operation_type": op,
                     "allowed": allowed, "requires_approval": bool(requires_approval),
                     "capability_state": capability_state, "reserved": reserved})
        if create_request and allowed and requires_approval:
            # PC B2 裁定（backend-five16 分片 C）：透传 resource。
            # 静默丢弃会把资源绑单降格为通用单（批准可被通用
            # 消费偷走）；space 不在此解析，由 create_approval_
            # request 的 B1 单点回填（resolve_bot_space）决定，
            # 消费面 resource+space 全等匹配不变。
            req = self.create_approval_request(
                agent_id=agent_id, category=category, action=action,
                operation_type=op, session_id=session_id,
                title=title or f"{CATEGORY_LABELS[category]}.{action} 待审批",
                detail=approval_reason or "", resource=resource,
                actor=actor or f"bot:{agent_id}")
            result["approval_request"] = req
        return result

    # -- approval requests (chat cards) --------------------------------------------

    def create_approval_request(self, agent_id: str, title: str,
                                category: Optional[str] = None,
                                action: Optional[str] = None,
                                operation_type: Optional[str] = None,
                                session_id: Optional[str] = None,
                                detail: str = "",
                                timeout_seconds: int = 86400,
                                actor: Optional[str] = None,
                                resource: Optional[str] = None,
                                space_id: Optional[str] = None,
                                args: Optional[Dict[str, Any]] = None,
                                ) -> Dict[str, Any]:
        judged_title = title_or_none(title)
        if judged_title is None:
            raise PermissionValidationError("title 必填（单行，≤1000 字）")
        title = judged_title
        judged_detail = detail_or_none(detail)
        if judged_detail is None:
            raise PermissionValidationError("detail 无效（≤5000 字）")
        detail = judged_detail
        # Category/action are matching keys here, not only the
        # eight permission categories (vault/use is a real
        # internal pair): judge token shape, not vocabulary.
        if category is not None and operation_or_none(category) is None:
            raise PermissionValidationError("category 无效")
        if action is not None and operation_or_none(action) is None:
            raise PermissionValidationError("action 无效")
        if operation_type is not None and operation_or_none(
                operation_type) is None:
            raise PermissionValidationError("operation_type 无效")
        if session_id is not None:
            session_id = id_or_none(session_id)
            if session_id is None:
                raise PermissionValidationError("session_id 无效")
        if resource is not None and not (
                isinstance(resource, str) and resource.strip()
                and len(resource) <= 512 and "\n" not in resource
                and "\x00" not in resource):
            raise PermissionValidationError("resource 无效")
        if space_id is not None and space_id != "":
            space_id = id_or_none(space_id)
            if space_id is None:
                raise PermissionValidationError("space_id 无效")
        agent_id = self._require_agent(agent_id)
        op = union_operation(operation_type, action)
        from src.common.duration_value import clamped_duration
        expires = (datetime.now(timezone.utc)
                   + timedelta(seconds=clamped_duration(
                       timeout_seconds, default=86400.0,
                       low=60.0, high=30 * 86400.0))).isoformat()
        # Space 写回填（backend-five6 分片 D）：调用方未指定 space_id
        # （None）时按服务端 bot 绑定解析（resolve_bot_space 唯一
        # 绑定真相），通用单不再恒 NULL-space 对成员不可见；显式
        # "" 是 global_legacy 意图不改写；无绑定解析为 None 时保持
        # 旧标记（resource 绑单 ""、通用单 None），不伪造归属。
        # resource 绑单消费按 space 全等匹配：vault 等调用方显式
        # 传 space 不受影响，未指定者回填为 bot 本 Space 与消费面
        # effective_space 同源。
        resolved_space = space_id
        if resolved_space is None:
            try:
                from src.company_space import resolve_bot_space

                resolved_space = resolve_bot_space(agent_id)
            except Exception:  # noqa: BLE001 - 解析不可用不伪造归属
                resolved_space = None
        if resolved_space:
            stored_space: Optional[str] = id_or_none(resolved_space)
            if stored_space is None and resource:
                stored_space = ""
        elif resource:
            stored_space = ""
        else:
            stored_space = None
        row = self.store.insert_request({
            "request_id": _uuid(), "agent_id": agent_id, "session_id": session_id,
            "category": category, "action": action, "operation_type": op,
            "title": title, "detail": detail,
            "reserved": op in RESERVED_OPERATIONS,
            "created_at": utc_now_iso(), "expires_at": expires,
            "resource": resource or None,
            "space_id": stored_space,
            # P1 参数绑定：args 给定时指纹+脱敏目标摘要入单，
            # 消费须同参；未给 args 的存量路径（vault 资源绑单
            # 等）指纹为空，只被未绑参消费匹配。
            "args_fingerprint": (args_fingerprint(args)
                                 if args is not None else None),
            "target_summary": (target_summary(args)
                               if args is not None else None)})
        self._audit(actor or f"bot:{agent_id}", agent_id,
                    "approval_request_created",
                    {"request_id": row["request_id"], "operation_type": op,
                     "reserved": row["reserved"],
                     "resource": row.get("resource"),
                     "space_id": row.get("space_id"),
                     "args_fingerprint": row.get("args_fingerprint"),
                     "target_summary": row.get("target_summary")})
        if self._push_notifier is not None:
            try:
                self._push_notifier(row)
            except Exception:
                pass  # 推送 best-effort，不阻断审批创建（同 approval_push 口径）
        # 真实审批源 -> 11 状态 awaiting_approval（W1 接通）。
        emit_avatar_event_safe(agent_id, "approval.requested",
                               {"source": "permission_center.approval_request",
                                "request_id": row["request_id"],
                                "operation_type": op})
        return self._request_view(row)

    @staticmethod
    def _request_view(row: Dict[str, Any]) -> Dict[str, Any]:
        view = dict(row)
        view["card"] = {
            "type": "approval_request",
            "request_id": row["request_id"],
            "agent_id": row["agent_id"],
            "session_id": row.get("session_id"),
            "title": row["title"],
            "detail": row.get("detail", ""),
            "operation_type": row["operation_type"],
            "target_summary": row.get("target_summary") or "",
            "args_fingerprint": row.get("args_fingerprint"),
            "reserved_boundary": bool(row["reserved"]),
            "status": row["status"],
            "approver": "hughes",
            "actions": ["approve", "reject"] if row["status"] == "pending" else [],
        }
        return view

    def list_approval_requests(self, agent_id: Optional[str] = None,
                               status: Optional[str] = None,
                               session_id: Optional[str] = None
                               ) -> List[Dict[str, Any]]:
        return [self._request_view(r) for r in
                self.store.list_requests(agent_id, status, session_id)]

    def decide_approval_request(self, request_id: str, approve: bool,
                                decided_by: str = "hughes",
                                note: str = "",
                                approver_authorized: bool = False,
                                ) -> Dict[str, Any]:
        # Only canonical bools decide: approve="false" must not
        # approve, approver_authorized="false" must not bypass
        # the Hughes-only decider check.
        judged_approve = flag_or_none(approve)
        if judged_approve is None:
            raise PermissionValidationError("approve 只能 true|false")
        approve = judged_approve
        approver_authorized = flag_or_none(approver_authorized) is True
        judged_by = actor_or_none(decided_by)
        if judged_by is None:
            raise PermissionValidationError("审批人只能是 Hughes")
        decided_by = judged_by
        row = self.store.get_request(request_id)
        if not row:
            raise PermissionNotFoundError(f"approval request 不存在: {request_id}")
        if row["status"] != "pending":
            raise PermissionConflictError(f"审批已处置（{row['status']}），不可重复决定")
        if row.get("expires_at") and _binding_expired(row):
            self.store.decide_request(request_id, "expired", "system",
                                      "超时未批", utc_now_iso())
            raise PermissionConflictError("审批已过期")
        # 保留边界审批人只能是 Hughes 本人：decided_by 记真实
        # 操作者（网关透传账号 principal）；非 hughes 名义时须
        # 网关已做根账号门控并显式 approver_authorized，服务层
        # 直调冒名一律拒绝。
        if decided_by != "hughes" and not approver_authorized:
            raise PermissionValidationError("审批人只能是 Hughes")
        clean_note = note_or_none(note, MAX_DECISION_NOTE_CHARS)
        if clean_note is None:
            raise PermissionValidationError(
                f"决定备注无效（上限 {MAX_DECISION_NOTE_CHARS} 字符）")
        decided = self.store.decide_request(
            request_id, "approved" if approve else "rejected",
            decided_by, clean_note, utc_now_iso())
        if decided is None:
            raise PermissionConflictError("审批已被处置")
        self._audit(decided_by, row["agent_id"],
                    "approval_approved" if approve else "approval_rejected",
                    {"request_id": request_id,
                     "operation_type": row["operation_type"],
                     "reserved": row["reserved"]})
        emit_avatar_event_safe(
            row["agent_id"],
            "approval.granted" if approve else "approval.rejected",
            {"source": "permission_center.approval_decision",
             "request_id": request_id})
        return self._request_view(decided)

    @staticmethod
    def _consume_shape_ok(agent_id: Any, category: Any, action: Any,
                          operation_type: Any, resource: Any,
                          space_id: Any) -> bool:
        """Consume/claim binding shape: garbage matches nothing
        (fail-closed None, never a sqlite bind crash)."""
        if id_or_none(agent_id) is None:
            return False
        for value in (category, action, operation_type):
            if value is not None and operation_or_none(value) is None:
                return False
        if resource is not None and not (
                isinstance(resource, str) and len(resource) <= 512
                and "\n" not in resource and "\x00" not in resource):
            return False
        if space_id is not None and space_id != "" \
                and id_or_none(space_id) is None:
            return False
        return True

    def consume_approved_request(
        self, agent_id: str, category: Optional[str],
        action: Optional[str], operation_type: Optional[str],
        resource: Optional[str] = None,
        space_id: Optional[str] = None,
        args: Optional[Dict[str, Any]] = None,
        actor: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """消费一条已批准未消费的同类审批（Runtime 重试放行凭据）。

        审批通过后员工重试同一操作时凭此放行一次，消费后即失效，
        不是长期免批。无匹配返回 None。resource 非空时只消费绑该
        资源且 Space 全等的批准；为空时只消费未绑资源的批准。
        """
        if not self._consume_shape_ok(agent_id, category, action,
                                      operation_type, resource, space_id):
            return None
        row = self.store.consume_approved_request(
            agent_id, category, action,
            union_operation(operation_type, action),
            resource=resource, space_id=space_id,
            fingerprint=(args_fingerprint(args)
                         if args is not None else None))
        if row is None:
            return None
        self._audit(actor or f"bot:{agent_id}", agent_id,
                    "approval_consumed",
                    {"request_id": row["request_id"],
                     "operation_type": row["operation_type"],
                     "resource": row.get("resource")})
        return self._request_view(row)

    # -- approval claims (vault-chat-atomic 两单可恢复认领) -------------

    def claim_approved_request(
        self, agent_id: str, category: Optional[str],
        action: Optional[str], operation_type: Optional[str],
        kind: str = "tool", resource: Optional[str] = None,
        space_id: Optional[str] = None, lease_seconds: int = 120,
        args: Optional[Dict[str, Any]] = None,
        actor: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """认领已批准批准（占位消费、工具未执行前可 release）。

        聊天 vault 两单收口：工具批准与保险库批准先 claim，
        注入/复核失败批量 release 恢复，执行前批量 finalize。
        审计只记单号/claim/kind，绝不记明文。
        """
        judged_kind = operation_or_none(kind)
        if judged_kind is None or not self._consume_shape_ok(
                agent_id, category, action, operation_type,
                resource, space_id):
            return None
        kind = judged_kind
        row = self.store.claim_approved_request(
            agent_id, category, action,
            union_operation(operation_type, action),
            claim_id=_uuid(), kind=kind, resource=resource,
            space_id=space_id, lease_seconds=lease_seconds,
            fingerprint=(args_fingerprint(args)
                         if args is not None else None))
        if row is None:
            return None
        self._audit(actor or f"bot:{agent_id}", agent_id,
                    "approval_claimed",
                    {"request_id": row["request_id"],
                     "claim_id": row["claim_id"], "kind": kind,
                     "operation_type": row["operation_type"],
                     "resource": row.get("resource")})
        view = self._request_view(row)
        view["claim_id"] = row["claim_id"]
        view["claim_kind"] = kind
        view["claim_expires_at"] = row["claim_expires_at"]
        return view

    def release_approval_claims(self, claim_ids: List[str],
                                agent_id: Optional[str] = None,
                                reason: str = "") -> List[str]:
        """补偿 release：批准恢复未消费、重试复用同单。幂等。"""
        done = self.store.release_claims(claim_ids_or_empty(claim_ids))
        for claim_id in done:
            self._audit(f"bot:{agent_id}" if agent_id else None,
                        agent_id, "approval_claim_released",
                        {"claim_id": claim_id, "reason": reason})
        return done

    def finalize_approval_claims(self, claim_ids: List[str],
                                 agent_id: Optional[str] = None) -> bool:
        """执行开始批量 finalize（全有全无）；失败调用方不执行。"""
        return bool(self.finalize_approval_claims_detailed(
            claim_ids, agent_id=agent_id)["ok"])

    def finalize_approval_claims_detailed(
            self, claim_ids: List[str],
            agent_id: Optional[str] = None) -> Dict[str, Any]:
        """finalize 详细结果（at-most-once，见 store 同名方法）。

        审计只记 claim_id/outcome，绝不记明文；重复 finalize
        记 approval_claim_finalize_rejected，不冒充已 release。
        """
        ids = claim_ids_or_empty(claim_ids)
        try:
            result = self.store.finalize_claims_detailed(ids)
        except RuntimeError:
            result = {"ok": False, "outcome": "conflict", "states": {}}
        if result["ok"]:
            for claim_id in ids:
                self._audit(f"bot:{agent_id}" if agent_id else None,
                            agent_id, "approval_claim_finalized",
                            {"claim_id": claim_id})
        elif ids:
            self._audit(f"bot:{agent_id}" if agent_id else None,
                        agent_id, "approval_claim_finalize_rejected",
                        {"claim_ids": ids,
                         "outcome": result["outcome"],
                         "states": result.get("states") or {}})
        return result

    def complete_approval_claims(self, claim_ids: List[str],
                                 agent_id: Optional[str] = None) -> List[str]:
        done = self.store.complete_claims(claim_ids_or_empty(claim_ids))
        for claim_id in done:
            self._audit(f"bot:{agent_id}" if agent_id else None,
                        agent_id, "approval_claim_completed",
                        {"claim_id": claim_id})
        return done

    def reconcile_expired_claims(
            self, agent_id: Optional[str] = None,
            limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """崩溃遗留 claimed 租约过期对账 release（批准复用）。

        懒对账与后台 sweeper 共用；limit 限批（sweeper 传）。
        审计只记单号/claim/kind，绝不记明文。
        """
        released = self.store.reconcile_expired_claims(limit=limit)
        for claim in released:
            _claim_agent = claim.get("agent_id") or agent_id
            self._audit(f"bot:{_claim_agent}" if _claim_agent else None,
                        _claim_agent,
                        "approval_claim_reconciled",
                        {"claim_id": claim["claim_id"],
                         "request_id": claim["request_id"],
                         "kind": claim.get("kind")})
        return released

    @staticmethod
    def _retention_params(retention_days: Any, max_rows: Any,
                          default_days: float, default_cap: int):
        """Retention params: real numbers only (bool excluded);
        garbage raises ValueError before anything is purged."""
        import math

        if retention_days is None:
            days = default_days
        elif type(retention_days) in (int, float) and math.isfinite(
                retention_days) and retention_days >= 0:
            days = float(retention_days)
        else:
            raise ValueError("retention_days must be finite and >= 0")
        if max_rows is None:
            cap = default_cap
        elif type(max_rows) is int and max_rows >= 0:
            cap = max_rows
        else:
            raise ValueError("max_rows must be a non-negative integer")
        return days, cap

    def purge_terminal_claims(
            self, retention_days: Optional[float] = None,
            max_rows: Optional[int] = None,
            limit: int = 200) -> List[Dict[str, Any]]:
        """claim 终态行保留清理（sweeper 定期调用，限批）。

        只删已终态且过保留期（或超总量上限的最旧终态行）；
        claimed/在途 finalized/待批批准绝不动，删行不复活批准。
        审计 approval_claim_retention_purged 只记 claim_id/state/
        计数/策略参数——行删后凭审计仍可追溯，绝无明文。
        """
        from .store import (DEFAULT_CLAIM_RETENTION_DAYS,
                            DEFAULT_CLAIM_RETENTION_MAX_ROWS)
        days, cap = self._retention_params(
            retention_days, max_rows, DEFAULT_CLAIM_RETENTION_DAYS,
            DEFAULT_CLAIM_RETENTION_MAX_ROWS)
        purged = self.store.purge_terminal_claims(
            retention_days=days, max_rows=cap, limit=limit)
        if purged:
            states: Dict[str, int] = {}
            reasons: Dict[str, int] = {}
            for row in purged:
                states[row["state"]] = states.get(row["state"], 0) + 1
                reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
            self._audit("system", None,
                        "approval_claim_retention_purged",
                        {"claim_ids": [r["claim_id"] for r in purged],
                         "request_ids": [r["request_id"] for r in purged],
                         "states": states, "reasons": reasons,
                         "retention_days": days, "max_rows": cap})
        return purged

    def purge_audit_events(
            self, retention_days: Optional[float] = None,
            max_rows: Optional[int] = None,
            limit: int = 200) -> Dict[str, Any]:
        """审计表保留清理（sweeper 定期调用，限批）。

        只删过保留期（默认 180 天）的审计行；上限默认 100000
        只观测报 over_cap，绝不删未过期行。清理本身记审计
        audit_retention_purged：只记被删 id/kind 直方/ts 范围/
        策略参数——不带被删行 detail 原文（脱敏），行删后凭
        该事件仍可追溯删了什么、何时删的。
        """
        from .store import (DEFAULT_AUDIT_RETENTION_DAYS,
                            DEFAULT_AUDIT_RETENTION_MAX_ROWS)
        days, cap = self._retention_params(
            retention_days, max_rows, DEFAULT_AUDIT_RETENTION_DAYS,
            DEFAULT_AUDIT_RETENTION_MAX_ROWS)
        result = self.store.purge_audit_events(
            retention_days=days, max_rows=cap, limit=limit)
        purged = result["purged"]
        if purged:
            kinds: Dict[str, int] = {}
            for row in purged:
                kinds[row["kind"]] = kinds.get(row["kind"], 0) + 1
            self._audit("system", None, "audit_retention_purged",
                        {"audit_event_ids":
                         [r["audit_event_id"] for r in purged],
                         "kinds": kinds,
                         "oldest_ts": purged[0]["ts"],
                         "newest_ts": purged[-1]["ts"],
                         "retention_days": days, "max_rows": cap,
                         "remaining": result["remaining"],
                         "over_cap": result["over_cap"]})
        return result

    def record_backfill_backup_purge(
            self, purged: List[Dict[str, Any]],
            retention_days: float, max_count: int) -> None:
        """回填备份保留清理留痕：记审计（只记 basename/理由/
        策略参数，不记路径全貌与文件内容）。无删除不记。"""
        rows = backfill_purge_rows(purged)
        if not rows:
            return
        reasons: Dict[str, int] = {}
        for row in rows:
            reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
        self._audit("system", None,
                    "backfill_backup_retention_purged",
                    {"files": [r["name"] for r in rows],
                     "reasons": reasons,
                     "retention_days": judged_retention_number(
                         retention_days, 90.0),
                     "max_count": int(judged_retention_number(
                         max_count, 5.0))})

    def active_claim_for_request(
            self, request_id: str) -> Optional[Dict[str, Any]]:
        return self.store.active_claim_for_request(request_id)

    def list_audit(self, agent_id: Optional[str] = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
        return self.store.list_audit(agent_id, limit)
