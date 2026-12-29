"""G2 高级设置六组配置：schema、校验归一与联动判定（后端事实源）。

六组：identity 身份组织 / model_memory 模型记忆 / skills_tools
Skills工具 / security 安全审批 / collaboration 协作通知 /
budget 预算限制。整份存 bots.advanced_config JSON 列，创建与编辑
同一规则（validate_advanced_config），刷新/重启后详情读后端真值。

铁律：
- 保留边界 payment/purchase/contract/spending/credential（付款/
  购买/合同/支出/API Key）恒需 Hughes 确认，任何「全部开放」或
  配置字段都不能绕过：试图写 reserved 自动放行一律 422。
- Memory 不越权：部门共享须有部门，Space/公司知识须已归属
  公司 Space，否则 422，不静默降级冒充已共享。
- 协作对象只许同 Space 员工（网关层查库校验），撤销即失效：
  判定每次读最新配置，不缓存授权。
- 预算软提醒不中断：budget_status 只产出提醒级别，永不产出拦截。
- Skill 可用 != 工具获准：disabled_skills 管 Skill 启停，
  工具执行授权以权限中心 grants + runtime_gate 为准。
"""

from __future__ import annotations

import copy
from typing import Any, Dict, List, Optional

from src.common.money_amount import finite_nonnegative
from src.common.role_value import parse_collaboration_role
from src.common.config_value import (entries_or_none, mapping_or_empty,
                                     stored_entries, text_or_empty,
                                     text_or_none, true_bool)
from src.common.ratio_value import bounded_ratio

RESERVED_OPERATIONS = ("payment", "purchase", "contract", "spending", "credential")
RESERVED_NOTE = "付款 / 购买 / 合同 / 支出 / API Key 始终需 Hughes 确认，不在「全部开放」范围内"

MEMORY_SCOPES_EXT = ("private", "department", "space", "company", "global")
APPROVAL_POLICIES = ("ask_all", "ask_risky", "auto_all")
PERMISSION_PROFILES = ("inherit_global", "readonly", "custom", "all_open", "template")
COLLAB_MODES = ("same_space", "selected", "none")
NOTIFY_EVENTS = ("completed", "blocked", "approval", "budget")
TOOL_CATEGORY_KEYS = ("browser", "computer", "terminal", "files", "mcp", "plugins")

DEFAULT_ADVANCED_CONFIG: Dict[str, Any] = {
    "version": 1,
    "identity": {"position": "", "collaboration_role": "member", "is_chief": False},
    "model_memory": {
        "provider_id": "",
        "memory": {
            "private": True,
            "department_shared": False,
            "space_knowledge": False,
            "company_knowledge": False,
        },
    },
    "skills_tools": {
        "disabled_skills": [],
        "disabled_apps": [],
        "plugins_enabled": True,
        "mcp_enabled": True,
        "tool_categories": {k: True for k in TOOL_CATEGORY_KEYS},
    },
    "security": {
        "permission_profile": "inherit_global",
        "approval_policy": "ask_risky",
        "reserved_boundary": list(RESERVED_OPERATIONS),
    },
    "collaboration": {
        "mode": "same_space",
        "peer_agent_ids": [],
        "scope": "same_space",
        "notifications": {k: True for k in NOTIFY_EVENTS},
    },
    "budget": {
        "soft_limit_usd": None,
        "warn_at_ratio": 0.8,
        "monthly_token_limit": None,
        "model_resource_note": "",
        "soft_only": True,
    },
    "effect": {
        "saved_note": "已保存到后端",
        "effective_note": "新消息/新任务起生效；运行中任务不热更新，继续按启动时配置执行",
    },
}


class AdvancedConfigError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _err(code: str, msg: str) -> AdvancedConfigError:
    return AdvancedConfigError(code, msg)


def _as_dict(v: Any, code: str) -> Dict[str, Any]:
    if v is None:
        return {}
    if not isinstance(v, dict):
        raise _err(code, "高级设置分组必须是对象")
    return v


def _str_list(v: Any, code: str, limit: int = 200) -> List[str]:
    # config_value authority: container items never str()-repr
    # into a saved list (secret riding), bare strings rejected.
    out = entries_or_none(v, limit=limit)
    if out is None:
        raise _err(code, "列表项须为非空短字符串")
    return out


def _bool(v: Any, default: bool) -> bool:
    return v if isinstance(v, bool) else default


def _judged_department(value: Any) -> str:
    """Canonical department or "" (department-check-b).

    Raw equality let two garbage departments (``null`` /
    ``agent:alice`` / entity spellings) share department memory
    while fullwidth/NFD/double-space variants of one real
    department split; judgement delegates to the sole department
    authority, whitespace collapsed as the registry face does.
    """
    if not isinstance(value, str):
        return ""
    from src.common.space_value import department_or_none
    judged = department_or_none(" ".join(str.__str__(value).split()))
    return judged or ""


def derive_memory_scope(memory: Dict[str, Any]) -> str:
    mem = mapping_or_empty(memory)
    if true_bool(mem.get("company_knowledge")):
        return "company"
    if true_bool(mem.get("space_knowledge")):
        return "space"
    if true_bool(mem.get("department_shared")):
        return "department"
    return "private"


def memory_from_scope(scope: str) -> Dict[str, bool]:
    return {
        "private": True,
        "department_shared": scope in ("department", "space", "company", "global"),
        "space_knowledge": scope in ("space", "company", "global"),
        "company_knowledge": scope in ("company", "global"),
    }


def validate_advanced_config(
    raw: Any,
    *,
    department: str = "",
    space_id: str = "",
    company_id: str = "",
    provider_id: str = "",
    memory_scope: str = "",
) -> Dict[str, Any]:
    """归一化六组配置；非法/越权抛 AdvancedConfigError（网关转 422）。

    raw 为 None/空时按列字段（department/space/provider/memory_scope）
    生成默认配置，保证老员工详情也有完整六组真值可读。
    """
    cfg = copy.deepcopy(DEFAULT_ADVANCED_CONFIG)
    data = _as_dict(raw, "invalid_advanced_config")
    unknown = set(data) - set(cfg)
    if unknown:
        # Never echo/sort caller keys (mixed-type keys crash
        # sorted(); container keys ride repr into the error).
        raise _err("invalid_advanced_config", "未知高级设置分组")

    ident = _as_dict(data.get("identity"), "invalid_identity")
    position = text_or_none(ident.get("position"), 200)
    if position is None and ident.get("position") is not None:
        raise _err("invalid_identity", "职位须为短文本")
    cfg["identity"]["position"] = position or ""
    # 角色判定唯一权威 role_value：大小写/空白规范化，
    # observer 旧拼写归一成员，非字符串/未知词拒绝。
    role = parse_collaboration_role(ident.get("collaboration_role"))
    if role is None:
        raise _err("invalid_identity", "协作角色不合法")
    cfg["identity"]["collaboration_role"] = role
    # JARVIS 总负责人可由员工担任（管所有空间、向 Hughes 汇报）；
    # 空间主管向 JARVIS 汇报。is_chief 与 role 同步。
    cfg["identity"]["is_chief"] = role == "chief"

    mm = _as_dict(data.get("model_memory"), "invalid_model_memory")
    pid = text_or_empty(mm.get("provider_id"), 128) or text_or_empty(provider_id, 128)
    if len(pid) > 128:
        raise _err("invalid_provider_id", "Provider ID 过长")
    cfg["model_memory"]["provider_id"] = pid
    mem_in = mm.get("memory")
    if mem_in is None and memory_scope:
        memory = memory_from_scope(text_or_empty(memory_scope, 64).lower())
    else:
        mem = _as_dict(mem_in, "invalid_memory")
        memory = {
            "private": True,  # 私有记忆恒开，不可关（关了等于无记忆员工）
            "department_shared": _bool(mem.get("department_shared"), False),
            "space_knowledge": _bool(mem.get("space_knowledge"), False),
            "company_knowledge": _bool(mem.get("company_knowledge"), False),
        }
    if memory["department_shared"] and not _judged_department(department):
        raise _err("memory_scope_exceeds", "部门共享记忆须先归属部门，不能越权共享")
    if (memory["space_knowledge"] or memory["company_knowledge"]) and not (
        text_or_empty(space_id, 128) and text_or_empty(company_id, 128)
    ):
        raise _err("memory_scope_exceeds", "Space/公司知识须先归属公司 Space，不能越权共享")
    cfg["model_memory"]["memory"] = memory

    st = _as_dict(data.get("skills_tools"), "invalid_skills_tools")
    cfg["skills_tools"]["disabled_skills"] = _str_list(
        st.get("disabled_skills"), "invalid_skills_tools")
    # 连接应用默认全开（含未连接，连接后才生效；执行层须同时查
    # 连接状态），disabled_apps 是关闭个别应用名单，关掉即失效。
    # 旧 connected_apps 白名单保留兼容判定，不再由前端写入。
    cfg["skills_tools"]["disabled_apps"] = _str_list(
        st.get("disabled_apps"), "invalid_skills_tools")
    if st.get("connected_apps") is not None:
        cfg["skills_tools"]["connected_apps"] = _str_list(
            st.get("connected_apps"), "invalid_skills_tools")
        if st.get("disabled_apps") is None:
            # 纯旧白名单配置不注入空 disabled_apps，否则判定会误判全开
            cfg["skills_tools"].pop("disabled_apps", None)
    cfg["skills_tools"]["plugins_enabled"] = _bool(st.get("plugins_enabled"), True)
    cfg["skills_tools"]["mcp_enabled"] = _bool(st.get("mcp_enabled"), True)
    cats_in = _as_dict(st.get("tool_categories"), "invalid_skills_tools")
    for k in TOOL_CATEGORY_KEYS:
        cfg["skills_tools"]["tool_categories"][k] = _bool(cats_in.get(k), True)

    sec = _as_dict(data.get("security"), "invalid_security")
    # 保留边界不可绕：任何自动放行保留操作/改写保留清单的尝试拒绝。
    for key in ("reserved_auto_approve", "auto_approve_reserved",
                "bypass_reserved_boundary"):
        if sec.get(key):
            raise _err("reserved_boundary_locked",
                       f"保留边界不可绕过：{RESERVED_NOTE}")
    if "reserved_boundary" in sec and sec["reserved_boundary"] is not None:
        given = _str_list(sec["reserved_boundary"], "invalid_security")
        if set(given) != set(RESERVED_OPERATIONS):
            raise _err("reserved_boundary_locked",
                       f"保留边界清单不可改写：{RESERVED_NOTE}")
    profile = text_or_empty(sec.get("permission_profile"), 64) or "inherit_global"
    if profile not in PERMISSION_PROFILES:
        raise _err("invalid_security", "Permission Profile 不合法")
    approval = text_or_empty(sec.get("approval_policy"), 64) or "ask_risky"
    if approval not in APPROVAL_POLICIES:
        raise _err("invalid_security", "Approval Policy 不合法")
    cfg["security"] = {
        "permission_profile": profile,
        "approval_policy": approval,
        "reserved_boundary": list(RESERVED_OPERATIONS),
        "reserved_note": RESERVED_NOTE,
    }

    col = _as_dict(data.get("collaboration"), "invalid_collaboration")
    mode = text_or_empty(col.get("mode"), 64) or "same_space"
    if mode not in COLLAB_MODES:
        raise _err("invalid_collaboration", "协作模式不合法")
    peers = _str_list(col.get("peer_agent_ids"), "invalid_collaboration")
    if mode == "selected" and not peers:
        raise _err("invalid_collaboration", "指定协作对象模式须至少选一位同 Space 员工")
    if mode != "selected":
        peers = peers  # 保留已选名单，切回 selected 时不丢；判定以 mode 为准
    notif_in = _as_dict(col.get("notifications"), "invalid_collaboration")
    cfg["collaboration"] = {
        "mode": mode,
        "peer_agent_ids": peers,
        "scope": "same_space",  # 跨公司协作恒禁止，不可配置放宽
        "notifications": {k: _bool(notif_in.get(k), True) for k in NOTIFY_EVENTS},
    }

    bud = _as_dict(data.get("budget"), "invalid_budget")
    soft = bud.get("soft_limit_usd")
    if soft is not None:
        soft = finite_nonnegative(soft)
        if soft is None:
            raise _err("invalid_budget", "预算软上限须为数字")
        if soft > 1_000_000:
            raise _err("invalid_budget", "预算软上限超出合理范围")
    ratio = bounded_ratio(
        bud.get("warn_at_ratio", 0.8), low=0.0, high=1.0)
    if ratio is None or ratio == 0:
        raise _err("invalid_budget", "预算提醒比例须在 0-1 之间")
    token_limit = bud.get("monthly_token_limit")
    if token_limit is not None:
        # Strict limit judgement (limit_value authority): bool
        # int(True)=1, 1.5 truncating to 1 and inf crashing int()
        # all silently rewrote the limit (limit-check 2026-12-26).
        from src.common.limit_value import token_limit_or_none
        token_limit = token_limit_or_none(token_limit)
        if token_limit is None:
            raise _err(
                "invalid_budget",
                "月 Token 软上限须为 0 到 1000000000000 的整数")
    if bud.get("hard_stop"):
        raise _err("invalid_budget", "预算只做软提醒不中断，不支持硬停配置")
    cfg["budget"] = {
        "soft_limit_usd": soft,
        "warn_at_ratio": ratio,
        "monthly_token_limit": token_limit,
        "model_resource_note": text_or_empty(bud.get("model_resource_note"), 500),
        "soft_only": True,
    }
    return cfg


def collaboration_allowed(config: Any, peer_agent_id: str,
                          *, same_space: bool) -> bool:
    """协作判定读最新配置：撤销（移出名单/改模式）即时失效。"""
    if not same_space:
        return False  # 禁跨公司，配置不可放宽
    if not isinstance(config, dict):
        return False
    raw_col = config.get("collaboration")
    if raw_col is not None and not isinstance(raw_col, dict):
        return False
    col = mapping_or_empty(raw_col)
    mode = col.get("mode") or "same_space"
    if mode == "none":
        return False
    if mode == "selected":
        peer = text_or_empty(peer_agent_id, 128)
        return bool(peer) and peer in stored_entries(
            col.get("peer_agent_ids"))
    # Garbage stored mode fails closed, never open to everyone.
    return mode == "same_space"


def memory_visible_to(config: Any, *, same_department: bool,
                      same_space: bool, same_company: bool,
                      is_self: bool) -> bool:
    """Memory 可见判定：私有仅自己；共享按归属逐级放行不越权。

    H2 修正：公司知识的语义就是跨 Space 同公司可见，不再叠加
    same_space（否则与 Space 知识无区别）；Space 知识须同 Space；
    部门共享须同部门且 Space 相容（调用方以 space_id 精确相等
    传 same_space，未绑定员工只与未绑定员工相容，防同名部门跨
    Space 串读）。
    """
    if is_self:
        return True
    mem = mapping_or_empty(mapping_or_empty(
        mapping_or_empty(config).get("model_memory")).get("memory"))
    # Only real True shares; stored "false" never reads enabled.
    if true_bool(mem.get("company_knowledge")) and same_company:
        return True
    if true_bool(mem.get("space_knowledge")) and same_space:
        return True
    if true_bool(mem.get("department_shared")) \
            and same_department and same_space:
        return True
    return False


def bot_memory_visible(reader: Any, source: Any) -> bool:
    """reader 员工能否检索 source 员工的记忆（按 source 的配置判定）。

    reader/source 为 Bot 行 dict（id/department/space_id/company_id/
    advanced_config）。归属字段须非空才算同归属：两个未绑定员工
    不因 company_id 同为空串就互读公司知识；部门同名但分属不同
    Space 不互读。每次读最新配置，撤销共享即时失效。
    """
    reader = mapping_or_empty(reader)
    source = mapping_or_empty(source)
    r_id = text_or_empty(reader.get("id"), 128)
    if r_id and r_id == text_or_empty(source.get("id"), 128):
        return True
    r_dept = _judged_department(reader.get("department"))
    s_dept = _judged_department(source.get("department"))
    r_space = text_or_empty(reader.get("space_id"), 128)
    s_space = text_or_empty(source.get("space_id"), 128)
    r_company = text_or_empty(reader.get("company_id"), 128)
    s_company = text_or_empty(source.get("company_id"), 128)
    return memory_visible_to(
        source.get("advanced_config"),
        same_department=bool(r_dept and r_dept == s_dept),
        # Space 相容 = 精确相等（含双未绑定）；Space/公司知识的
        # 配置校验已保证 source 绑定了 Space，未绑定 reader 的
        # space_id 为空串，天然不相等、读不到。
        same_space=(r_space == s_space),
        same_company=bool(r_company and r_company == s_company),
        is_self=False,
    )


def notification_allowed(config: Any, event: str) -> bool:
    """通知偏好判定：completed/blocked/approval/budget 四类开关。

    未知事件一律放行（不吞新事件）；配置缺失按默认全开。每次读
    最新配置，关掉即时过滤。
    """
    if event not in NOTIFY_EVENTS:
        return True
    # 形状判定（notify-check）：非 dict 配置读默认全开，不崩；
    # 只有规范 False 关（写面 _bool 已规范化，垃圾读默认）。
    collab = config.get("collaboration") if isinstance(config, dict) else None
    notif = collab.get("notifications") if isinstance(collab, dict) else None
    if not isinstance(notif, dict):
        return True
    return notif.get(event) is not False


def app_allowed(config: Any, app_id: str) -> bool:
    """连接应用默认全开，disabled_apps 关闭个别（还须应用已连接）。

    旧配置只有 connected_apps 白名单时按白名单判定，兼容已保存员工。
    """
    st = mapping_or_empty(mapping_or_empty(config).get("skills_tools"))
    app = text_or_empty(app_id, 128)
    if not app:
        return False
    if isinstance(st.get("disabled_apps"), (list, str)):
        return app not in stored_entries(st["disabled_apps"])
    if st.get("connected_apps"):
        return app in stored_entries(st["connected_apps"])
    return True


def skill_enabled(config: Any, skill_name: str) -> bool:
    st = mapping_or_empty(mapping_or_empty(config).get("skills_tools"))
    skill = text_or_empty(skill_name, 128)
    return bool(skill) and skill not in stored_entries(
        st.get("disabled_skills"))


def _usd_to_cents(value: float) -> int:
    """USD -> cents, HALF_UP (banker's rounding misjudges x.xx5)."""
    from decimal import ROUND_HALF_UP, Decimal

    return int((Decimal(str(value)) * 100).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))


def budget_status(config: Any, *, spent_usd: Optional[float],
                  tokens_used: Optional[int] = None,
                  agent_id: str = "", space_id: str = "",
                  unpriced_event_count: int = 0) -> Dict[str, Any]:
    """预算软提醒：只提醒不中断（never blocks）。

    Core-fusion B：判定唯一引擎是 Paperclip budget_policy
    （evaluate_budget）；本函数只是把员工高级设置
    （soft_limit_usd / warn_at_ratio / monthly_token_limit）换算成
    Paperclip policy 的适配层，旧自研阈值判定已删。Hughes 边界：
    无硬性预算上限，hard_stop_enabled 恒 False，超限只产
    over_soft_limit 级别 + 审批建议，blocks_work 恒 False。
    未定价费用（spent_usd 为 None 且有未定价调用）产
    unpriced_usage 级别，不静默 ok、不拿 0 充数。
    """
    from ..integrations.paperclip.budget_policy import (
        BudgetMetric,
        BudgetPolicy,
        BudgetScopeType,
        evaluate_budget,
    )

    bud = mapping_or_empty(mapping_or_empty(config).get("budget"))
    # Caller/stored garbage never crashes int()/float() here:
    # invalid spent reads unknown (unpriced path), invalid token
    # count reads absent, invalid unpriced count reads zero.
    spent_usd = (finite_nonnegative(spent_usd)
                 if spent_usd is not None else None)
    if isinstance(tokens_used, bool) or not isinstance(tokens_used, int) \
            or tokens_used < 0:
        tokens_used = None
    if isinstance(unpriced_event_count, bool) \
            or not isinstance(unpriced_event_count, int) \
            or unpriced_event_count < 0:
        unpriced_event_count = 0
    soft_raw = bud.get("soft_limit_usd")
    soft = finite_nonnegative(soft_raw) if soft_raw is not None else None
    ratio = bounded_ratio(bud.get("warn_at_ratio"), low=0.0, high=1.0)
    if ratio is None or ratio == 0:
        ratio = 0.8
    warn_percent = max(1, min(99, round(ratio * 100)))
    token_limit = bud.get("monthly_token_limit")
    if token_limit is not None:
        from src.common.limit_value import token_limit_or_none
        judged = token_limit_or_none(token_limit)
        # Stored invalid limit reads as 0 (any use is over the
        # soft limit and surfaces), never silently unlimited.
        token_limit = 0 if judged is None else judged
    scope_id = text_or_empty(agent_id, 128) or "unbound-agent"
    space = text_or_empty(space_id, 128)

    def _policy(amount: int, metric: BudgetMetric) -> BudgetPolicy:
        return BudgetPolicy(
            scope_type=BudgetScopeType.AGENT,
            scope_id=scope_id,
            space_id=space,
            amount=max(0, amount),
            metric=metric,
            warn_percent=warn_percent,
            hard_stop_enabled=False,
        )

    def _view(result: Any, *, observed_unknown: bool = False) -> Dict[str, Any]:
        return {
            "source": "paperclip_budget_policy",
            "status": result.status.value,
            "threshold_type": (
                result.threshold_type.value if result.threshold_type else None),
            "scope_type": result.scope_type.value,
            "scope_id": result.scope_id,
            "space_id": result.space_id,
            "metric": result.metric.value,
            "window_kind": result.window_kind.value,
            "amount_cents": result.amount,
            "observed_cents": None if observed_unknown else result.observed_amount,
            "remaining_cents": None if observed_unknown else result.remaining_amount,
            "utilization_percent": (
                None if observed_unknown else result.utilization_percent),
            "warn_percent": result.warn_percent,
            "hard_stop_enabled": False,
            "unpriced_event_count": result.unpriced_event_count,
            "recommended_action": result.recommended_action,
            "window_start": (
                result.window_start.isoformat() if result.window_start else None),
            "window_end": (
                result.window_end.isoformat() if result.window_end else None),
        }

    level = "ok"
    evaluation: Optional[Dict[str, Any]] = None
    if soft is not None and spent_usd is not None:
        result = evaluate_budget(
            _policy(_usd_to_cents(soft), BudgetMetric.BILLED_CENTS),
            _usd_to_cents(spent_usd),
            unpriced_event_count=unpriced_event_count,
        )
        evaluation = _view(result)
        if result.observed_amount >= result.amount and (
                result.amount > 0 or result.observed_amount > 0):
            level = "over_soft_limit"
        elif result.status.value == "warning":
            level = "near_soft_limit"
    elif soft is not None and unpriced_event_count > 0:
        # 费用未知：评估只为产出未定价软提醒，observed 不拿 0 充数。
        result = evaluate_budget(
            _policy(_usd_to_cents(soft), BudgetMetric.BILLED_CENTS),
            0,
            unpriced_event_count=unpriced_event_count,
        )
        evaluation = _view(result, observed_unknown=True)
        level = "unpriced_usage"
    if token_limit is not None and tokens_used is not None:
        token_result = evaluate_budget(
            _policy(token_limit, BudgetMetric.TOKENS),
            tokens_used,
        )
        if evaluation is None:
            evaluation = _view(token_result)
        if tokens_used >= token_limit and (
                token_limit > 0 or tokens_used > 0):
            level = "over_soft_limit"
            if soft is None:
                evaluation = _view(token_result)
    return {
        "level": level,
        "soft_only": True,
        "blocks_work": False,
        "spent_usd": spent_usd,
        "soft_limit_usd": soft,
        "evaluation": evaluation,
        "note": "预算为软提醒：达到阈值只通知 Hughes，不中断员工工作",
    }
