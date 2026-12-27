"""Runtime 工具执行闸（JARVIS 2.0 集成波 W1）。

真实工具分发入口（``JarvisAssistant._execute_tool``）在执行前
调用 :func:`check_tool`，把 D 线 ``PermissionCenterService.evaluate``
双轴评估接进 Runtime：

- denied -> 拦截，不执行，返回明确原因；
- requires_approval -> 生成审批请求（聊天审批卡）并暂停该
  操作（不执行）；Hughes 批准后员工重试同一操作，凭一次性
  消费凭据放行（``consume_approved_request``），不是长期免批；
- 保留边界 payment/purchase/contract/spending/credential
  （付款/购买/合同/支出/API Key）必审批，auto_all 与兼容
  模式都不能放宽。

默认兼容语义（为什么不一接闸就全锁死）：
实查默认状态——无绑定员工 inherit_global，全局默认 grants
为空（validate 后全 denied）、审批 ask_risky。若直接严格
evaluate，所有现有员工/jarvis 的一切工具都会被 denied，
功能全锁死。故默认 ``compat`` 模式按轴判定「是否已配置」
（``configuration_state``）：未配置轴视为未表态，兼容放行
非保留操作；已配置轴严格拦截/请示。Hughes 给某员工设了
权限（哪怕 readonly）或审批策略后，该员工立即进入严格
双轴。保留边界在 compat 下仍必审批。

环境开关 ``JARVIS_PERMISSION_RUNTIME_GATE``：
- 未设 / ``compat``（默认）：上述兼容语义；
- ``enforce``：全严格，未配置员工也按 evaluate 拦截
  （配置齐全后可切）；
- ``off``：关闭闸门（显式运维选择，保留边界亦不拦，
  仅作故障回退，不要长期开）。
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Any, Dict, Optional, Tuple

from .service import (
    CATEGORIES,
    RESERVED_OPERATIONS,
    RISKY_OPERATIONS,
    PermissionCenterService,
    normalize_operation,
)
from src.common.permission_value import (
    claim_ids_or_empty, declared_operation_texts, detail_or_none,
    evaluation_or_none, id_or_none, operation_or_none,
    tool_name_or_none)
from src.common.reserved_boundary import reserved_operation_in

from .store import args_fingerprint, target_summary

logger = logging.getLogger(__name__)

ENV_GATE_MODE = "JARVIS_PERMISSION_RUNTIME_GATE"

#: 聊天工具名 -> (权限类别, 动作, operation_type)。
#: 覆盖 kernel_tools.make_tools 的全部工具；未知工具走
#: external_mcp/call_tool 兜底（已配置员工须显式授予）。
TOOL_PERMISSION_MAP: Dict[str, Tuple[str, str, str]] = {
    "search_memory": ("data_management", "read", "read"),
    "query_audit": ("data_management", "read", "read"),
    "system_status": ("data_management", "read", "read"),
    "python_compute": ("computer_terminal", "exec_command", "exec_command"),
    "personal_set_preference": ("data_management", "modify", "modify"),
    "personal_add_fact": ("data_management", "modify", "modify"),
    "personal_set_display_name": ("data_management", "modify", "modify"),
    "read_file": ("filesystem", "read", "read"),
    "list_files": ("filesystem", "read", "read"),
    "list_correction_rules": ("data_management", "read", "read"),
    "manage_correction_rules": ("data_management", "modify", "modify"),
    "manage_bots": ("agent_collaboration", "manage_department", "manage_department"),
    "backup_now": ("data_management", "export", "export"),
    "cloud_backup": ("browser_network", "upload", "upload"),
    "team_orchestrate": ("agent_collaboration", "dispatch_task", "dispatch_task"),
    "delegate_to_team": ("agent_collaboration", "dispatch_task", "dispatch_task"),
    "morning_briefing": ("data_management", "read", "read"),
    "briefing_broadcast": ("communication", "send_message", "send_message"),
    "push_notifications": ("communication", "send_message", "send_message"),
    "routine_templates": ("data_management", "read", "read"),
    "device_sync": ("external_mcp", "use_authorized_account", "use_authorized_account"),
    "voice_status": ("data_management", "read", "read"),
    "android_app_status": ("data_management", "read", "read"),
    "check_update": ("data_management", "read", "read"),
    "apply_update": ("development", "deploy", "deploy"),
    "usage_report": ("data_management", "read", "read"),
    "cost_routing": ("data_management", "modify", "modify"),
    "run_skill": ("external_mcp", "call_tool", "call_tool"),
    "list_skill_packages": ("data_management", "read", "read"),
    "inspect_skill_package": ("data_management", "read", "read"),
    "install_skill_package": ("computer_terminal", "install_software", "install_software"),
    "upgrade_skill_package": ("computer_terminal", "install_software", "install_software"),
    "uninstall_skill_package": ("filesystem", "delete", "delete"),
    "desktop_control_status": ("data_management", "read", "read"),
    "control_desktop": ("computer_terminal", "computer_control", "computer_control"),
}

#: args 里显式声明操作类型的键（保留边界据此识别，不扫全文
#: 猜测——读一篇提到 payment 的文件不是付款操作）。
_OPERATION_ARG_KEYS = ("operation_type", "operation", "action_type")

_service: Optional[PermissionCenterService] = None
_service_db_path: Optional[str] = None
_service_lock = threading.Lock()


def get_gate_service() -> PermissionCenterService:
    """进程内闸门 service 单例（与网关 API 同一 DB 文件）。

    按解析出的 DB 路径缓存：环境变量切换数据目录时重建，
    避免单例钉死旧库（测试隔离/运维切目录都靠这个）。
    """
    global _service, _service_db_path
    from .store import default_db_path

    path = default_db_path()
    with _service_lock:
        if _service is None or _service_db_path != path:
            _service = PermissionCenterService()
            _service_db_path = path
            # claim 后台 sweeper 装配（与 gateway api get_service
            # 同一单例口径）：纯 runtime 路径（不经 vault/api）
            # 也定期回收崩溃残留+终态行保留清理；装配失败不
            # 阻断闸门，懒对账仍兜底。
            try:
                from .claim_sweeper import start_claim_sweeper
                start_claim_sweeper(_service)
            except Exception:  # noqa: BLE001 - 懒对账仍兜底
                pass
        return _service


def _reset_gate_service() -> None:
    """测试用：丢弃单例，下次按当前环境重建。"""
    global _service, _service_db_path
    with _service_lock:
        _service = None
        _service_db_path = None


def gate_mode() -> str:
    raw = os.environ.get(ENV_GATE_MODE, "").strip().lower()
    if raw in ("off", "0", "false", "disabled", "disable"):
        return "off"
    if raw in ("enforce", "strict", "on"):
        return "enforce"
    if raw in ("", "compat", "ask_risky", "compatible"):
        return "compat"
    logger.warning(
        "未知 %s=%r，按 compat 处理", ENV_GATE_MODE, raw)
    return "compat"


_READONLY_OPERATIONS = frozenset(
    {"read", "browse", "search", "general", "read_email",
     "read_message", "receive_task", "scoped_dirs", "scoped_network"})


def _operation_rank(operation: str) -> int:
    """操作严厉度：保留边界 > 高风险 > 一般写 > 只读。"""
    if operation in RESERVED_OPERATIONS:
        return 3
    if operation in RISKY_OPERATIONS:
        return 2
    if operation in _READONLY_OPERATIONS:
        return 0
    return 1


# 高风险动词别名：工具名/自报用 remove/exec/install 等说法时
# 归一到 RISKY 规范名，否则 delete_record 自报 read 时 operation
# =delete_record 不在 RISKY 集，ask_risky 不请示（并集判定漏口）。
_RISKY_ALIASES = {
    "remove": "delete", "erase": "delete", "destroy": "delete",
    "exec": "exec_command", "execute_command": "exec_command",
    "install": "install_software", "send_mail": "send_email",
}


def _normalize_op(value: str) -> str:
    op = normalize_operation(value)
    return _RISKY_ALIASES.get(op, op)


def _scan_op(text: str) -> Optional[str]:
    """自由文本（工具名/复合自报）保守扫描：保留词元（含
    checkout/spend/expense/credential 等别名，reserved_boundary
    唯一真相源）优先，其次高风险词元。复合写法 make_payment /
    payment.execute / delete_record 不许靠拼写绕过并集判定。"""
    hit = reserved_operation_in(text)
    if hit:
        return hit
    tokens = [t for t in str(text or "").lower()
              .replace("-", "_").replace(".", "_").replace("/", "_")
              .split("_") if t]
    candidates = list(tokens) + [
        f"{a}_{b}" for a, b in zip(tokens, tokens[1:])]
    for candidate in candidates:
        normalized = _normalize_op(candidate)
        if normalized in RISKY_OPERATIONS:
            return normalized
    return None


def map_tool(
    tool_name: str,
    tool_id: Optional[str] = None,
    args: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, str]:
    """工具 -> (category, action, operation_type)。

    并集判定（P1）：系统判定（映射表 + 工具名保留词）与 args
    自报 operation_type 取更严者——自报只许升级（read_file 自报
    payment 按保留边界批），绝不许降级（pay_invoice /
    uninstall 自报 read 仍按 payment/delete 批）。args 是 LLM
    不可信输入，自报 read 不是免批凭据。
    """
    # 工具名判定（permission-check 续批）：容器/无界名不 str()
    # 化成 repr operation，垃圾名按未知工具 call_tool 兜底。
    name = tool_name_or_none(tool_name) or ""
    category, action, operation = TOOL_PERMISSION_MAP.get(
        name, ("external_mcp", "call_tool",
               operation_or_none(name) or "call_tool"))
    # 系统判定：工具名命中保留词即保留边界、命中高风险词即
    # 高风险（不看自报，只许升级不许降级映射表判定）。
    lowered = name.lower()
    token_list = [t for t in lowered.replace("-", "_").split("_") if t]
    candidates = list(token_list) + [
        f"{a}_{b}" for a, b in zip(token_list, token_list[1:])]
    name_op = None
    for candidate in candidates:
        normalized = _normalize_op(candidate)
        if normalized in RESERVED_OPERATIONS:
            name_op = normalized
            break
        if normalized in RISKY_OPERATIONS and name_op is None:
            name_op = normalized
    # 保留词元全集扫描（checkout/spend/credential 等别名）：
    # 工具名自带保留语义时自报 read 不许降级。
    scanned = _scan_op(name)
    if scanned and (name_op is None
                    or _operation_rank(scanned) > _operation_rank(name_op)):
        name_op = scanned
    if name_op is None:
        for reserved in RESERVED_OPERATIONS:
            if reserved in lowered:
                name_op = reserved
                break
    if name_op and _operation_rank(name_op) > _operation_rank(operation):
        operation = name_op
    # 自报并集：全部声明键取更严者（operation_type=read +
    # action_type=payment 不许靠键位藏保留声明），复合写法
    # （make_payment）经词元扫描升级，声明只许升级不许降级。
    declared = None
    declared_values = []
    if isinstance(args, dict):
        declared_values = [args[key] for key in _OPERATION_ARG_KEYS
                           if key in args]
    elif args is not None:
        # args 非 dict（裸串/容器自报）同样只许升级不许藏。
        declared_values = [args]
    for value in declared_values:
        texts = declared_operation_texts(value)
        if not texts:
            if value is None or value == "":
                continue
            # 垃圾自报形状：升级过只读，不信任其无害。
            candidate = "call_tool"
            if declared is None or _operation_rank(candidate) > \
                    _operation_rank(declared):
                declared = candidate
            continue
        for text in texts:
            candidate = _scan_op(text) or _normalize_op(text)
            if declared is None or _operation_rank(candidate) > \
                    _operation_rank(declared):
                declared = candidate
    if declared and _operation_rank(declared) > _operation_rank(operation):
        operation = declared
        # 自报升级到本类已知动作时动作轴同步升级（如 filesystem
        # read 自报 delete），权限轴按更严动作判定。
        if declared in CATEGORIES.get(category, []):
            action = declared
    return category, action, operation


def _decision(
    decision: str,
    *,
    mode: str,
    category: str,
    action: str,
    operation: str,
    reason: Optional[str] = None,
    evaluation: Optional[Dict[str, Any]] = None,
    approval_request: Optional[Dict[str, Any]] = None,
    peek: bool = False,
    approval_claim: Optional[Dict[str, Any]] = None,
    claim_in_progress: bool = False,
) -> Dict[str, Any]:
    return {
        "decision": decision,
        "allowed": decision == "allow",
        "requires_approval": decision == "awaiting_approval",
        "gate_mode": mode,
        "category": category,
        "action": action,
        "operation_type": operation,
        "reserved_boundary": operation in RESERVED_OPERATIONS,
        "reason": reason,
        "evaluation": evaluation,
        "approval_request": approval_request,
        # peek=True 表示只预检：未建单、未消费批准，allow 不等于
        # 已放行执行，调用方真执行前须再走非 peek check_tool。
        "peek": peek,
        # vault-chat-atomic：claim 模式认领的工具批准载体
        # （{claim_id,request_id,expires_at}）；注入失败 release
        # 恢复、执行前与保险库 claim 批量 finalize。
        "approval_claim": approval_claim,
        # 同类批准已被在途调用 claim：重复提交复用同单暂停，
        # 不刷新审批卡。
        "claim_in_progress": claim_in_progress,
    }


def _find_gate_request(
    svc: PermissionCenterService, agent_id: str, category: str,
    action: str, operation: str, status: str,
    fingerprint: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """找同类未过期审批（不消费）：peek 与待批复用共用。

    匹配口径与 consume_approved_request 的通用消费一致：
    agent+category+action+operation 且 resource 为空（绑资源的
    保险库批准绝不算工具批准），已消费/已过期不算。
    """
    try:
        rows = svc.list_approval_requests(
            agent_id=agent_id, status=status)
    except Exception:  # noqa: BLE001 - 查不到按无处理，消费仍是判据
        return None
    op = normalize_operation(operation)
    for req in rows if isinstance(rows, (list, tuple)) else []:
        if not isinstance(req, dict):
            continue
        if req.get("category") != category \
                or req.get("action") != action \
                or normalize_operation(req.get("operation_type")) != op:
            continue
        if req.get("resource"):
            continue
        if (req.get("args_fingerprint") or None) != fingerprint:
            continue
        if req.get("consumed_at"):
            continue
        # 到期判定故障按已过期 fail-closed，不崩闸、不误认批准。
        try:
            from src.common.expiry import iso_expired

            expired = iso_expired(req.get("expires_at")) is True
        except Exception:  # noqa: BLE001
            expired = True
        if expired:
            continue
        return req
    return None


def _find_claimed_gate_request(
    svc: PermissionCenterService, agent_id: str, category: str,
    action: str, operation: str,
    fingerprint: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """找同类已被在途调用 claim 的批准（重复提交复用同单）。

    已批准且 consumed_at 在位、且 active claim 在途（claimed
    未过期或 finalized 执行窗内）才算；finalize 后执行完成/
    窗口过期的消费是已完成操作，重复提交按新操作建新单。
    """
    try:
        rows = svc.list_approval_requests(
            agent_id=agent_id, status="approved")
    except Exception:  # noqa: BLE001
        return None
    op = normalize_operation(operation)
    for req in rows if isinstance(rows, (list, tuple)) else []:
        if not isinstance(req, dict):
            continue
        if req.get("category") != category \
                or req.get("action") != action \
                or normalize_operation(req.get("operation_type")) != op:
            continue
        if req.get("resource") or not req.get("consumed_at"):
            continue
        if (req.get("args_fingerprint") or None) != fingerprint:
            continue
        try:
            claim = svc.active_claim_for_request(req["request_id"])
        except Exception:  # noqa: BLE001
            claim = None
        if claim is not None:
            return req
    return None


def reconcile_claims() -> None:
    """懒对账崩溃遗留 claim（best-effort，不阻断闸判定）。"""
    try:
        get_gate_service().reconcile_expired_claims()
    except Exception:  # noqa: BLE001
        logger.warning("approval claim reconcile failed", exc_info=True)


def release_claims(claim_ids, agent_id=None, reason=""):
    """补偿 release 一批 claim（批准恢复、重试复用）。

    claim_ids 判定走唯一权威：裸串是一个 claim，绝不 list()
    逐字拆（曾把 "claim123" 拆成单字逐个 release）。"""
    return get_gate_service().release_approval_claims(
        claim_ids_or_empty(claim_ids),
        agent_id=id_or_none(agent_id),
        reason=detail_or_none(reason) or "")


def finalize_claims(claim_ids, agent_id=None) -> bool:
    """执行前批量 finalize（全有全无）；False 时绝不执行。"""
    result = get_gate_service().finalize_approval_claims(
        claim_ids_or_empty(claim_ids), agent_id=id_or_none(agent_id))
    # 只认真 True 成功；"false" 等假值旗标不放行执行。
    return result is True


def finalize_claims_detailed(claim_ids, agent_id=None):
    """finalize 详细结果（重复 finalize 区分 already_finalized）。"""
    return get_gate_service().finalize_approval_claims_detailed(
        claim_ids_or_empty(claim_ids), agent_id=id_or_none(agent_id))


def complete_claims(claim_ids, agent_id=None):
    """执行返回后解除在途标记。"""
    return get_gate_service().complete_approval_claims(
        claim_ids_or_empty(claim_ids), agent_id=id_or_none(agent_id))


def check_tool(
    agent_id: str,
    tool_name: str,
    *,
    tool_id: Optional[str] = None,
    args: Optional[Dict[str, Any]] = None,
    session_id: Optional[str] = None,
    service: Optional[PermissionCenterService] = None,
    peek: bool = False,
    claim: bool = False,
) -> Dict[str, Any]:
    """工具执行前双轴闸。返回 decision: allow/deny/awaiting_approval。

    awaiting_approval 时审批请求已创建（或复用同类待批）、操作
    未执行（暂停）；批准后重试同一工具即消费凭据放行一次。
    闸门自身故障（DB 不可读等）fail-closed 为 deny 并写明
    原因，绝不静默放行已配置员工的操作。

    ``peek=True`` 只预检不建单不消费（vault-write-order 两单
    顺序）：带 vault_ref 的调用先 peek 本闸（deny 直接拒、不建
    保险库单），再预检保险库（未批暂停、本闸批准不被烧），
    最后非 peek 真过闸消费。peek 的 allow 只是「批准在位」，
    不是执行放行。

    ``claim=True``（聊天 vault 两单）：批准不直接烧掉，而是
    claim 占位（decision.approval_claim）；调用方注入保险库
    失败时 release 恢复批准、工具真正执行前与保险库 claim
    批量 finalize。崩溃遗留 claim 租约过期后对账恢复。
    """
    mode = gate_mode()
    # 严旗标/身份判定（permission-check 续批）：peek/claim
    # "false" 曾真值进预检/认领路（不建单/不消费）；容器
    # agent_id 曾 repr 进 actor 并照常 evaluate 放行。
    peek = peek is True
    claim = claim is True
    judged_agent = id_or_none(agent_id)
    judged_tool = tool_name_or_none(tool_name)
    category, action, operation = map_tool(tool_name, tool_id, args)
    if judged_agent is None or judged_tool is None:
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek,
            reason="员工或工具标识无效，已拦截（fail-closed）")
    agent_id = judged_agent
    tool_name = judged_tool
    tool_id = id_or_none(tool_id)
    session_id = id_or_none(session_id)
    # 审批绑参：本次调用 args 指纹，建单/复用/消费全程同指纹，
    # 批A的单消费不了B（args 为空按空参绑，口径恒定）。
    fingerprint = args_fingerprint(args if isinstance(args, dict) else {})
    actor = f"bot:{agent_id}"
    if mode == "off" and operation not in RESERVED_OPERATIONS:
        return _decision(
            "allow", mode=mode, category=category, action=action,
            operation=operation, peek=peek,
            reason="权限闸已由 JARVIS_PERMISSION_RUNTIME_GATE=off 关闭")
    if mode == "off":
        # 保留边界不随闸门开关降级：off 只关普通权限轴，
        # 付款/合同/支出/凭证仍建单须 Hughes 批准（审计优先2）。
        logger.warning(
            "权限闸 off 但命中保留边界 %s（工具 %s），仍按 compat 建单拦截",
            operation, tool_name)
        mode = "compat"
    # G2 Skills/Plugins/MCP 启停（与工具授权分开：Skill 可用 != 工具
    # 获准，两轴都过才执行）。读最新 advanced_config，关闭即时失效；
    # 配置读不到时不额外拦截（权限双轴仍照常判定）。
    try:
        from src.workbench.advanced_config import skill_enabled
        from src.workbench.store import get_workbench_store

        _bot = get_workbench_store().get_bot_unscoped(agent_id)
        _cfg = (_bot or {}).get("advanced_config") \
            if isinstance(_bot, dict) else {}
        if not isinstance(_cfg, dict):
            _cfg = {}
        _st = _cfg.get("skills_tools")
        if not isinstance(_st, dict):
            _st = {}
        if tool_name == "run_skill":
            _sid = ""
            if isinstance(args, dict):
                _sid = id_or_none(
                    args.get("skill_id") or args.get("skill")) or ""
            if _sid and not skill_enabled(_cfg, _sid):
                return _decision(
                    "deny", mode=mode, category=category, action=action,
                    operation=operation, peek=peek,
                    reason=f"Skill「{_sid}」已在该员工高级设置中关闭")
        if category == "external_mcp" and _st.get("mcp_enabled") is False:
            return _decision(
                "deny", mode=mode, category=category, action=action,
                operation=operation, peek=peek,
                reason="MCP 已在该员工高级设置中关闭")
    except Exception:  # noqa: BLE001 - 配置层故障不拖垮权限闸
        logger.warning("advanced_config gate lookup failed: %s", agent_id,
                       exc_info=True)
    svc = service or get_gate_service()
    try:
        svc.reconcile_expired_claims()
    except Exception:  # noqa: BLE001 - 对账失败不拖垮闸，claim/消费仍判据
        logger.warning("approval claim reconcile failed", exc_info=True)
    try:
        evaluation = svc.evaluate(
            agent_id, category, action, operation_type=operation,
            resource=tool_id or tool_name, session_id=session_id,
            actor=actor)
    except Exception as exc:  # noqa: BLE001 - 闸故障 fail-closed
        logger.warning("permission gate evaluate failed: %s", exc,
                       exc_info=True)
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek,
            reason="权限评估失败，已拦截（fail-closed）："
                   f"{type(exc).__name__}")

    # evaluation 形状判定：allowed/agent_exists "false" 曾真值
    # 放行/跳过未知员工分支，非 dict 曾崩闸。垃圾 fail-closed。
    judged_evaluation = evaluation_or_none(evaluation)
    if judged_evaluation is None:
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek,
            reason="权限评估结果无效，已拦截（fail-closed）")
    evaluation = judged_evaluation
    reserved = evaluation["reserved_boundary"]
    if not evaluation.get("agent_exists"):
        # 身份收敛过渡：员工运行时旧 ID（未入权威注册表）在 compat
        # 模式非保留操作兼容放行（不锁死现有功能），enforce 或
        # 保留边界一律拦截（不存在员工无法建审批请求）。
        if mode == "compat" and not reserved:
            return _decision(
                "allow", mode=mode, category=category, action=action,
                operation=operation, peek=peek, evaluation=evaluation,
                reason="员工未入权威注册表，compat 兼容放行非保留操作")
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek, evaluation=evaluation,
            reason=evaluation.get("reason") or "员工不存在")

    permission_configured = evaluation["permission_configured"]
    approval_configured = evaluation["approval_configured"]
    strict_permission = mode == "enforce" or permission_configured

    def _approval_path(reason: str) -> Dict[str, Any]:
        if peek:
            # 只预检：批准在位报 allow（未消费），待批在位报其单号，
            # 都没有报 awaiting 且不建单——建单等保险库先过。
            approved = _find_gate_request(
                svc, agent_id, category, action, operation, "approved",
                fingerprint=fingerprint)
            if approved is not None:
                return _decision(
                    "allow", mode=mode, category=category, action=action,
                    operation=operation, peek=peek, evaluation=evaluation,
                    approval_request=approved,
                    reason="工具批准已在位（预检未消费）")
            claimed = _find_claimed_gate_request(
                svc, agent_id, category, action, operation,
                fingerprint=fingerprint)
            if claimed is not None:
                return _decision(
                    "awaiting_approval", mode=mode, category=category,
                    action=action, operation=operation, peek=peek,
                    evaluation=evaluation, approval_request=claimed,
                    claim_in_progress=True,
                    reason="同类操作已批准并在执行中，重复提交复用"
                           "同一审批单，不重复建卡")
            pending = _find_gate_request(
                svc, agent_id, category, action, operation, "pending",
                fingerprint=fingerprint)
            return _decision(
                "awaiting_approval", mode=mode, category=category,
                action=action, operation=operation, peek=peek,
                evaluation=evaluation, approval_request=pending,
                reason=reason)
        # 先查已批准未消费凭据：批准后重试放行一次。claim 模式
        # 只占位认领（可 release 恢复），非 claim 直接消费。
        if claim:
            claimed_req = svc.claim_approved_request(
                agent_id, category, action, operation, kind="tool",
                args=args if isinstance(args, dict) else {},
                actor=actor)
            if claimed_req is not None:
                return _decision(
                    "allow", mode=mode, category=category, action=action,
                    operation=operation, peek=peek, evaluation=evaluation,
                    approval_request=claimed_req,
                    approval_claim={
                        "claim_id": claimed_req["claim_id"],
                        "request_id": claimed_req["request_id"],
                        "expires_at": claimed_req["claim_expires_at"]},
                    reason="已获 Hughes 批准，认领审批凭据待执行"
                           "（注入失败可恢复）")
        else:
            consumed = svc.consume_approved_request(
                agent_id, category, action, operation,
                args=args if isinstance(args, dict) else {},
                actor=actor)
            if consumed is not None:
                return _decision(
                    "allow", mode=mode, category=category, action=action,
                    operation=operation, peek=peek, evaluation=evaluation,
                    approval_request=consumed,
                    reason="已获 Hughes 批准，凭审批凭据放行一次")
        # 同类批准已被在途调用 claim：重复提交复用同单暂停，
        # 不刷新卡（两张单各批一次即可放行两次同类操作）。
        in_flight = _find_claimed_gate_request(
            svc, agent_id, category, action, operation,
            fingerprint=fingerprint)
        if in_flight is not None:
            return _decision(
                "awaiting_approval", mode=mode, category=category,
                action=action, operation=operation, peek=peek,
                evaluation=evaluation, approval_request=in_flight,
                claim_in_progress=True,
                reason="同类操作已批准并在执行中，重复提交复用"
                       "同一审批单，不重复建卡")
        # 同类待批复用同一单，暂停重试不刷重复审批卡（两张单
        # 各批一次即可放行两次同类操作）。
        request = _find_gate_request(
            svc, agent_id, category, action, operation, "pending",
            fingerprint=fingerprint)
        if request is None:
            summary = target_summary(
                args if isinstance(args, dict) else {})
            request = svc.create_approval_request(
                agent_id=agent_id,
                title=f"工具 {tool_name} 待审批"
                f"（{category}.{action} / {operation}）",
                category=category, action=action, operation_type=operation,
                session_id=session_id,
                detail=reason + (f"；目标：{summary}" if summary else ""),
                actor=actor,
                args=args if isinstance(args, dict) else {})
        return _decision(
            "awaiting_approval", mode=mode, category=category,
            action=action, operation=operation, peek=peek, evaluation=evaluation,
            approval_request=request, reason=reason)

    # 保留边界：必审批。仅当权限轴已配置且明确 denied（暂停/
    # 撤销/未授予）时先按权限轴拦截——审批不替代授权。
    if reserved:
        if strict_permission and not evaluation.get("allowed"):
            return _decision(
                "deny", mode=mode, category=category, action=action,
                operation=operation, peek=peek, evaluation=evaluation,
                reason=evaluation.get("reason")
                or "保留边界操作未获权限授予")
        return _approval_path(
            evaluation.get("approval_reason")
            or "保留边界（付款/购买/合同/支出/API Key），须 Hughes 审批")

    # 权限轴：已配置（或 enforce）严格，未配置 compat 放行。
    if strict_permission and not evaluation.get("allowed"):
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek, evaluation=evaluation,
            reason=evaluation.get("reason") or "权限未授予")

    # 审批规则 deny 是明确禁止，兼容模式也不放行。
    if evaluation.get("approval_denied"):
        return _decision(
            "deny", mode=mode, category=category, action=action,
            operation=operation, peek=peek, evaluation=evaluation,
            reason=evaluation.get("approval_reason")
            or evaluation.get("reason") or "审批策略禁止该操作")

    # 审批轴：任一轴已配置（或 enforce）按 evaluate 请示——
    # 已给员工配过权限，默认 ask_risky 就该生效；全未配置时
    # compat 不请示（旧行为），否则 python_compute 等高风险
    # 工具会被逐次暂停锁死现有功能。
    if (mode == "enforce" or approval_configured
            or permission_configured) and \
            evaluation.get("requires_approval"):
        return _approval_path(
            evaluation.get("approval_reason") or "审批策略要求请示")

    reason = None
    if mode == "compat" and not permission_configured:
        reason = "员工未配置权限，兼容放行（配置后严格双轴）"
    return _decision(
        "allow", mode=mode, category=category, action=action,
        operation=operation, peek=peek, evaluation=evaluation, reason=reason)
