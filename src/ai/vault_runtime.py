"""保险库批准后取用接进 Bot runtime 工具执行路径（vault-runtime）。

接点：``JarvisAssistant._execute_tool`` 权限闸放行后、工具执行前；
旁路面 ``ToolRouter.execute`` 与 MCP adapter（外部 call_tool /
内部 call_internal_tool）经 ``prepare_vault_execution`` 同口径解析，
不另起审批/存储。
工具 args 声明 ``vault_ref``（单个 dict 或 dict 列表）：

    {"vault_ref": {"entry_id": "<条目id>", "field": "password",
                   "inject_as": "password"}}
    {"vault_ref": [{"entry_id": "...", "field": "username",
                    "inject_as": "username"},
                   {"entry_id": "...", "field": "password",
                    "inject_as": "password"}]}

语义：
- 模型只写 entry_id/field/inject_as，永不见明文；原 args（只有
  引用）才是 SSE 前端、LLM 上下文、聊天历史所见。
- 解析须 Hughes 已批准且未消费、绑本条目+本 Space 的 credential
  审批（gateway.vault.resolve_entry_fields_for_approved_use 一次性
  消费）；同一次调用同一条目多字段只消费一次批准。
- 未批准时自动建（或复用待批）审批并返回 awaiting_approval，
  工具不执行；批准后重试同一调用即放行一次。锁定/条目或字段
  不存在/引用非法一律拒绝，不建审批、不回明文。
- 明文以 SecretStr 注入执行参数副本，只进工具执行内存；工具
  output/error 返回前递归脱敏，注册表审计对注入参数不记摘要。
- flag ``JARVIS_VAULT_RUNTIME_USE`` 默认开（Hughes 批准本身即闸，
  未批绝不解析）；设 off/0/false/disabled 时 vault_ref 原样透传
  工具、不解析不消费，行为与接通前一致。
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

ENV_FLAG = "JARVIS_VAULT_RUNTIME_USE"
VAULT_REF_KEY = "vault_ref"
_MASK = "••••••••"
_INJECT_AS_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
_MAX_REFS = 8


class SecretStr(str):
    """明文载体：值可被工具真实使用，repr 恒掩码（日志/审计防线）。

    str() / f-string / json 序列化仍是真值——工具若回显，靠
    scrub_secrets 在返回前脱敏；本类只堵 repr 路径（如
    observability ENTER DEBUG 日志的 args repr）。
    """

    __slots__ = ()

    def __repr__(self) -> str:
        return f"'{_MASK}'"


def vault_runtime_enabled() -> bool:
    raw = os.environ.get(ENV_FLAG, "").strip().lower()
    return raw not in ("off", "0", "false", "disabled", "disable", "no")


def parse_vault_refs(args: Dict[str, Any]) -> Optional[List[Dict[str, str]]]:
    """args 含 vault_ref 时归一为引用列表；无引用返回 None。

    引用非法抛 ValueError（调用方拒绝执行，不建审批）。
    """
    if not isinstance(args, dict) or VAULT_REF_KEY not in args:
        return None
    raw = args.get(VAULT_REF_KEY)
    items = raw if isinstance(raw, list) else [raw]
    if not items or len(items) > _MAX_REFS:
        raise ValueError("vault_ref 须为 1-8 个引用")
    refs: List[Dict[str, str]] = []
    seen_inject: set = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("vault_ref 每项须为对象")
        entry_id = str(item.get("entry_id") or "").strip()
        field = str(item.get("field") or "").strip()
        inject_as = str(item.get("inject_as") or "").strip()
        if not entry_id or len(entry_id) > 200:
            raise ValueError("vault_ref.entry_id 非法")
        if not field or len(field) > 64:
            raise ValueError("vault_ref.field 非法")
        if not _INJECT_AS_RE.match(inject_as) \
                or inject_as == VAULT_REF_KEY \
                or inject_as.startswith("__"):
            raise ValueError("vault_ref.inject_as 非法")
        if inject_as in seen_inject:
            raise ValueError("vault_ref.inject_as 重复")
        seen_inject.add(inject_as)
        refs.append({"entry_id": entry_id, "field": field,
                     "inject_as": inject_as})
    return refs


def scrub_secrets(value: Any, secrets: List[str]) -> Any:
    """递归把明文子串替换为掩码（工具 output/error 返回前调用）。"""
    needles = [s for s in secrets if s]
    if not needles:
        return value
    if isinstance(value, str):
        out = value
        for needle in needles:
            out = out.replace(needle, _MASK)
        return out
    if isinstance(value, dict):
        return {k: scrub_secrets(v, needles) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        scrubbed = [scrub_secrets(v, needles) for v in value]
        return type(value)(scrubbed) if isinstance(value, tuple) else scrubbed
    return value


def inject_vault_refs(
    args: Dict[str, Any],
    refs: List[Dict[str, str]],
    *,
    agent_id: str,
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Optional[Dict[str, Any]], List[str], Optional[Dict[str, Any]]]:
    exec_args, secrets, error, _claims = _inject_vault_refs(
        args, refs, agent_id=agent_id, space_id=space_id,
        tool_name=tool_name, claim=False)
    return exec_args, secrets, error


def inject_vault_refs_claimed(
    args: Dict[str, Any],
    refs: List[Dict[str, str]],
    *,
    agent_id: str,
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Optional[Dict[str, Any]], List[str],
           Optional[Dict[str, Any]], List[str]]:
    """聊天两单 claim 注入：保险库批准只认领不烧。

    返回 (exec_args, secrets, error, claim_ids)。成功时
    claim_ids 待调用方执行前与工具 claim 批量 finalize；
    任一引用失败已认领的全部 release 恢复（多条目不烧前单），
    claim_ids 为空。明文只进 exec_args 内存。
    """
    return _inject_vault_refs(
        args, refs, agent_id=agent_id, space_id=space_id,
        tool_name=tool_name, claim=True)


def _inject_vault_refs(
    args: Dict[str, Any],
    refs: List[Dict[str, str]],
    *,
    agent_id: str,
    space_id: Optional[str] = None,
    tool_name: str = "",
    claim: bool = False,
) -> Tuple[Optional[Dict[str, Any]], List[str],
           Optional[Dict[str, Any]], List[str]]:
    """解析引用并注入执行参数副本。

    返回 (exec_args, secret_values, error_result)：成功时 error 为
    None；未批准时 error 为 awaiting_approval 结果（审批已建/复用，
    工具不执行）；其余拒绝 error 为 forbidden 结果。exec_args 不含
    vault_ref 本身。绝不记明文日志。
    """
    from src.gateway import vault as vault_mod

    exec_args = {k: v for k, v in args.items() if k != VAULT_REF_KEY}
    # 预检全部引用（不消费）：任一未批/锁定/不存在先拒绝，
    # 避免多条目时前一条批准已消费、后一条失败白烧。
    fields_wanted: Dict[str, List[str]] = {}
    for ref in refs:
        fields_wanted.setdefault(ref["entry_id"], []).append(ref["field"])
    for entry_id, wanted in fields_wanted.items():
        try:
            code = vault_mod.preflight_bot_use(
                entry_id, agent_id, space_id=space_id, fields=wanted)
        except Exception as exc:  # noqa: BLE001 - 预检故障 fail-closed
            logger.warning(
                "vault runtime preflight failed entry=%s agent=%s: %s",
                entry_id, agent_id, type(exc).__name__)
            return None, [], _forbidden("vault_unavailable", entry_id), []
        if code == "vault_use_not_approved":
            ref = next(r for r in refs if r["entry_id"] == entry_id)
            return None, [], _awaiting_approval(
                vault_mod, ref, agent_id, tool_name), []
        if code == "vault_use_claimed":
            ref = next(r for r in refs if r["entry_id"] == entry_id)
            return None, [], _claimed_approval(
                vault_mod, ref, agent_id, space_id), []
        if code:
            return None, [], _forbidden(code, entry_id), []
    fields_by_entry: Dict[str, Dict[str, str]] = {}
    secrets: List[str] = []
    claim_ids: List[str] = []

    def _release_claimed() -> None:
        if claim_ids:
            try:
                from src.permission_center import runtime_gate

                runtime_gate.release_claims(
                    claim_ids, agent_id=agent_id,
                    reason="vault_inject_failed")
            except Exception:  # noqa: BLE001 - 租约对账兜底恢复
                logger.warning(
                    "vault claim release failed agent=%s", agent_id,
                    exc_info=True)

    for ref in refs:
        entry_id = ref["entry_id"]
        if entry_id not in fields_by_entry:
            try:
                if claim:
                    claimed = vault_mod.claim_entry_use(
                        entry_id, agent_id, space_id=space_id,
                        verify_agent_space=True)
                    claim_ids.append(claimed["claim_id"])
                    fields_by_entry[entry_id] = claimed["fields"]
                else:
                    fields_by_entry[entry_id] = \
                        vault_mod.resolve_entry_fields_for_approved_use(
                            entry_id, agent_id, space_id=space_id)
            except PermissionError as exc:
                _release_claimed()
                code = str(exc)
                if code == "vault_use_not_approved":
                    return None, [], _awaiting_approval(
                        vault_mod, ref, agent_id, tool_name), []
                if code == "vault_use_claimed":
                    return None, [], _claimed_approval(
                        vault_mod, ref, agent_id, space_id), []
                return None, [], _forbidden(code, entry_id), []
            except Exception as exc:  # noqa: BLE001 - 解析故障 fail-closed
                _release_claimed()
                logger.warning(
                    "vault runtime resolve failed entry=%s agent=%s: %s",
                    entry_id, agent_id, type(exc).__name__)
                return None, [], _forbidden(
                    "vault_unavailable", entry_id), []
        fields = fields_by_entry[entry_id]
        if ref["field"] not in fields:
            # claim 路径字段竞态消失：release 全部认领不烧单；
            # plain 路径批准已消费，诚实拒绝须重新审批。
            _release_claimed()
            return None, [], _forbidden(
                "vault_field_not_found", entry_id), []
        value = str(fields[ref["field"]] or "")
        exec_args[ref["inject_as"]] = SecretStr(value)
        if value:
            secrets.append(value)
    return exec_args, secrets, None, claim_ids

def prepare_vault_execution(
    args: Any,
    *,
    agent_id: str = "",
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Any, List[str], Optional[List[str]],
           Optional[Dict[str, Any]]]:
    """各执行面（ToolRouter / MCP adapter 等旁路）共用的解析入口。

    返回 (exec_args, secret_values, sensitive_keys, error_result)：
    flag 关或 args 无 vault_ref 时原样透传（exec_args 即原 args、
    不解析不消费，行为与接通前一致）；引用非法或无员工身份时
    fail-closed 返回 forbidden（不建审批——审批必须绑员工+条目）；
    未批准返回 awaiting_approval（审批已建/复用，调用方暂停执行）；
    已批准一次性消费并注入 SecretStr 副本，原 args 不变。
    """
    if not vault_runtime_enabled() or not isinstance(args, dict) \
            or VAULT_REF_KEY not in args:
        return args, [], None, None
    try:
        refs = parse_vault_refs(args)
    except ValueError as exc:
        return None, [], None, {
            "success": False,
            "status": "forbidden",
            "error": f"保险库引用非法，拒绝执行：{exc}",
            "code": "vault_ref_invalid",
        }
    if not refs:
        return args, [], None, None
    agent = str(agent_id or "").strip()
    if not agent:
        return None, [], None, {
            "success": False,
            "status": "forbidden",
            "error": "保险库取用需要员工身份（agent_id）绑定审批，"
                     "无身份拒绝执行",
            "code": "vault_agent_required",
            "vault_entry_id": refs[0]["entry_id"],
        }
    exec_args, secrets, error = inject_vault_refs(
        args, refs, agent_id=agent, space_id=space_id,
        tool_name=tool_name)
    if error is not None:
        return None, [], None, error
    return exec_args, secrets, [r["inject_as"] for r in refs], None


def preflight_vault_execution(
    args: Any,
    *,
    agent_id: str = "",
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Optional[Dict[str, Any]]:
    """只预检不消费：可解析返回 None，否则返回暂停/拒绝结果。

    给「执行前还有另一道一次性 claim」的调用方（如 MCP 写类审批
    claim）先确认保险库批准在位，未批先建审批暂停，避免 claim
    已烧、工具却因 vault 未批没执行。flag 关/无引用返回 None。
    """
    if not vault_runtime_enabled() or not isinstance(args, dict) \
            or VAULT_REF_KEY not in args:
        return None
    try:
        refs = parse_vault_refs(args)
    except ValueError as exc:
        return {
            "success": False,
            "status": "forbidden",
            "error": f"保险库引用非法，拒绝执行：{exc}",
            "code": "vault_ref_invalid",
        }
    if not refs:
        return None
    agent = str(agent_id or "").strip()
    if not agent:
        return {
            "success": False,
            "status": "forbidden",
            "error": "保险库取用需要员工身份（agent_id）绑定审批，"
                     "无身份拒绝执行",
            "code": "vault_agent_required",
            "vault_entry_id": refs[0]["entry_id"],
        }
    from src.gateway import vault as vault_mod

    fields_wanted: Dict[str, List[str]] = {}
    for ref in refs:
        fields_wanted.setdefault(ref["entry_id"], []).append(ref["field"])
    for entry_id, wanted in fields_wanted.items():
        try:
            code = vault_mod.preflight_bot_use(
                entry_id, agent, space_id=space_id, fields=wanted)
        except Exception as exc:  # noqa: BLE001 - 预检故障 fail-closed
            logger.warning(
                "vault preflight failed entry=%s agent=%s: %s",
                entry_id, agent, type(exc).__name__)
            return _forbidden("vault_unavailable", entry_id)
        if code == "vault_use_not_approved":
            ref = next(r for r in refs if r["entry_id"] == entry_id)
            return _awaiting_approval(vault_mod, ref, agent, tool_name)
        if code == "vault_use_claimed":
            ref = next(r for r in refs if r["entry_id"] == entry_id)
            return _claimed_approval(vault_mod, ref, agent, space_id)
        if code:
            return _forbidden(code, entry_id)
    return None


def _awaiting_approval(vault_mod: Any, ref: Dict[str, str],
                       agent_id: str,
                       tool_name: str) -> Dict[str, Any]:
    """未批准：建/复用绑条目审批，暂停本次工具执行。"""
    try:
        req = vault_mod.request_entry_use_internal(
            ref["entry_id"], agent_id,
            purpose=f"工具 {tool_name} 执行时注入字段 {ref['field']}"
                    if tool_name else "工具执行注入",
            actor="runtime")
        request_id = req.get("approval_request_id")
    except Exception as exc:  # noqa: BLE001 - 建审批失败明示，不假装待批
        logger.warning(
            "vault runtime approval request failed entry=%s agent=%s: %s",
            ref["entry_id"], agent_id, type(exc).__name__)
        return _forbidden("vault_approval_unavailable", ref["entry_id"])
    return {
        "success": False,
        "status": "awaiting_approval",
        "error": ("保险库条目使用已暂停，等待 Hughes 审批"
                  "（保留边界 credential）；批准后重试同一操作即可执行，"
                  "明文不会出现在聊天中。"),
        "approval_request_id": request_id,
        "vault_entry_id": ref["entry_id"],
    }


def _claimed_approval(vault_mod: Any, ref: Dict[str, str],
                      agent_id: str,
                      space_id: Optional[str]) -> Dict[str, Any]:
    """批准已被在途调用 claim：重复提交复用同单暂停，不建新单。"""
    active = None
    try:
        active = vault_mod.active_use_claim(
            ref["entry_id"], agent_id, space_id=space_id)
    except Exception:  # noqa: BLE001
        active = None
    return {
        "success": False,
        "status": "awaiting_approval",
        "code": "vault_use_claimed",
        "error": ("保险库条目使用已批准并在执行中，重复提交复用"
                  "同一审批单，不重复建卡；稍后重试同一操作即可。"),
        "approval_request_id": (active or {}).get("request_id"),
        "vault_entry_id": ref["entry_id"],
        "claim_in_progress": True,
    }


def current_agent_space(agent_id: str) -> str:
    """员工当前实际 Space（迁 Space 复核用，只读）。"""
    from src.gateway import vault as vault_mod

    return vault_mod.agent_space_id(agent_id)


def vault_is_locked() -> bool:
    from src.gateway import vault as vault_mod

    return vault_mod.vault_locked()


def _forbidden(code: str, entry_id: str) -> Dict[str, Any]:
    messages = {
        "vault_locked": "保险库已锁定，拒绝取用",
        "vault_entry_not_found": "保险库条目不存在，拒绝取用",
        "vault_field_not_found": "保险库条目无此字段，拒绝取用",
        "vault_unavailable": "保险库不可用，拒绝取用",
        "vault_approval_unavailable": "审批请求未建立，拒绝取用",
        "vault_space_moved": "员工已迁移 Space，旧 Space 审批不"
                             "消费；请刷新会话后重试，将按新 "
                             "Space 重新审批",
        "vault_entry_other_space": "保险库条目属于其他 Space，"
                                   "拒绝取用",
    }
    return {
        "success": False,
        "status": "forbidden",
        "error": messages.get(code, "保险库取用被拒绝"),
        "code": code,
        "vault_entry_id": entry_id,
    }
