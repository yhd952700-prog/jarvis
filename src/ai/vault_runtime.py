"""保险库批准后取用接进 Bot runtime 工具执行路径（vault-runtime）。

接点：``JarvisAssistant._execute_tool`` 权限闸放行后、工具执行前；
旁路面 ``ToolRouter.execute`` 与 MCP adapter（外部 call_tool /
内部 call_internal_tool）经 ``prepare_vault_execution_claimed``
同口径 claim 解析，不另起审批/存储。全部执行面一律
claim/release/finalize（approval_claims，租约 120s），无 plain
一次性消费路径：执行前任一闸拒绝/竞态失败 release 恢复批准不
烧单，finalize 后失败/崩溃 at-most-once 不自动重跑，崩溃遗留
claimed 租约过期懒对账+后台 sweeper 定期回收
（permission_center.claim_sweeper，finalized 绝不回收）。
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
  审批（gateway.vault.claim_entry_use 只认领不烧，执行前
  finalize 才真正消费）；同一次调用同一条目多字段只认领一次。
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
    from src.common.env_parse import env_flag
    return env_flag(ENV_FLAG)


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
        from src.common.vault_value import vault_field_name, vault_id
        entry_id = vault_id(item.get("entry_id"))
        field = vault_field_name(item.get("field"))
        _inj = item.get("inject_as")
        inject_as = _inj.strip() if isinstance(_inj, str) else ""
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
    """递归把明文子串替换为掩码（工具 output/error 返回前调用）。

    dict 键/bytes/set 同脱敏；垃圾 needle 跳过不崩；环结构读掩码，
    绝不因脱敏本身崩掉把明文原样放行。
    """
    from src.common.vault_value import vault_needles
    needles = vault_needles(secrets)
    if not needles:
        return value
    # 长 needle 先替换，避免短针先啃掉长密钥残片。
    needles.sort(key=len, reverse=True)

    def _text(text: str) -> str:
        out = text
        for needle in needles:
            out = out.replace(needle, _MASK)
        return out

    def _walk(v: Any, seen: set) -> Any:
        if isinstance(v, str):
            return _text(v)
        if isinstance(v, (bytes, bytearray)):
            raw = bytes(v)
            for needle in needles:
                raw = raw.replace(needle.encode("utf-8", "ignore"), _MASK.encode("utf-8"))
            return raw if isinstance(v, bytes) else bytearray(raw)
        if isinstance(v, dict):
            if id(v) in seen:
                return _MASK
            seen = seen | {id(v)}
            return {(_text(k) if isinstance(k, str) else k):
                    _walk(val, seen) for k, val in v.items()}
        if isinstance(v, (list, tuple, set, frozenset)):
            if id(v) in seen:
                return _MASK
            seen = seen | {id(v)}
            items = [_walk(x, seen) for x in v]
            if isinstance(v, tuple):
                return tuple(items)
            if isinstance(v, (set, frozenset)):
                return type(v)(items)
            return items
        return v

    return _walk(value, set())


def inject_vault_refs_claimed(
    args: Dict[str, Any],
    refs: List[Dict[str, str]],
    *,
    agent_id: str,
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Optional[Dict[str, Any]], List[str],
           Optional[Dict[str, Any]], List[str]]:
    """claim 注入（聊天两单与旁路同口径）：批准只认领不烧。

    返回 (exec_args, secrets, error, claim_ids)。成功时
    claim_ids 待调用方执行前批量 finalize；
    任一引用失败已认领的全部 release 恢复（多条目不烧前单），
    claim_ids 为空。明文只进 exec_args 内存。
    """
    return _inject_vault_refs(
        args, refs, agent_id=agent_id, space_id=space_id,
        tool_name=tool_name)


def _inject_vault_refs(
    args: Dict[str, Any],
    refs: List[Dict[str, str]],
    *,
    agent_id: str,
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Optional[Dict[str, Any]], List[str],
           Optional[Dict[str, Any]], List[str]]:
    """解析引用并注入执行参数副本。

    返回 (exec_args, secret_values, error_result)：成功时 error 为
    None；未批准时 error 为 awaiting_approval 结果（审批已建/复用，
    工具不执行）；其余拒绝 error 为 forbidden 结果。exec_args 不含
    vault_ref 本身。绝不记明文日志。
    """
    from src.common.vault_value import vault_code, vault_id
    from src.gateway import vault as vault_mod

    agent_id = vault_id(agent_id)
    if not isinstance(args, dict) or not isinstance(refs, (list, tuple)) \
            or not refs or len(refs) > _MAX_REFS or any(
                not isinstance(r, dict)
                or not vault_id(r.get("entry_id"))
                or not isinstance(r.get("field"), str)
                or not isinstance(r.get("inject_as"), str)
                for r in refs):
        return None, [], _forbidden("vault_unavailable", ""), []
    if not agent_id:
        return None, [], _forbidden(
            "vault_agent_required", vault_id(refs[0].get("entry_id"))), []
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
            return None, [], _forbidden(
                vault_code(code), entry_id), []
    fields_by_entry: Dict[str, Dict[str, str]] = {}
    secrets: List[str] = []
    claim_ids: List[str] = []

    def _release_claimed() -> None:
        if claim_ids:
            try:
                vault_mod._approval_service().release_approval_claims(
                    claim_ids, agent_id=agent_id,
                    reason="vault_inject_failed")
            except Exception:  # noqa: BLE001 - 租约对账兜底恢复
                logger.warning(
                    "vault claim release failed agent=%s", agent_id)

    for ref in refs:
        entry_id = ref["entry_id"]
        if entry_id not in fields_by_entry:
            try:
                claimed = vault_mod.claim_entry_use(
                    entry_id, agent_id, space_id=space_id,
                    verify_agent_space=True)
                if not isinstance(claimed, dict) \
                        or not vault_id(claimed.get("claim_id")) \
                        or not isinstance(claimed.get("fields"), dict):
                    if isinstance(claimed, dict) and vault_id(
                            claimed.get("claim_id")):
                        claim_ids.append(vault_id(claimed["claim_id"]))
                    _release_claimed()
                    return None, [], _forbidden(
                        "vault_unavailable", entry_id), []
                claim_ids.append(vault_id(claimed["claim_id"]))
                fields_by_entry[entry_id] = claimed["fields"]
            except PermissionError as exc:
                _release_claimed()
                code = vault_code(str(exc))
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
            # 字段竞态消失：release 全部认领不烧单。
            _release_claimed()
            return None, [], _forbidden(
                "vault_field_not_found", entry_id), []
        raw_value = fields[ref["field"]]
        if not isinstance(raw_value, str):
            _release_claimed()
            return None, [], _forbidden(
                "vault_unavailable", entry_id), []
        value = raw_value
        exec_args[ref["inject_as"]] = SecretStr(value)
        if value:
            secrets.append(value)
    return exec_args, secrets, None, claim_ids


def prepare_vault_execution_claimed(
    args: Any,
    *,
    agent_id: str = "",
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> Tuple[Any, List[str], Optional[List[str]],
           Optional[Dict[str, Any]], List[str]]:
    """旁路执行面（ToolRouter / MCP adapter）共用的 claim 解析入口。

    返回 (exec_args, secret_values, sensitive_keys, error_result,
    claim_ids)：flag 关或 args 无 vault_ref 时原样透传（exec_args
    即原 args、不解析不认领，claim_ids 空）；引用非法或无员工
    身份 fail-closed 返回 forbidden（不建审批）；未批准返回
    awaiting_approval（审批已建/复用，调用方暂停执行）；已批准
    只 claim 认领并注入 SecretStr 副本，原 args 不变。

    调用方义务（与聊天面同口径）：工具真正执行前调
    ``finalize_vault_claims``（含锁/迁 Space 复核的
    ``finalize_vault_execution``），False 绝不执行并 release；
    执行前任一闸拒绝/竞态失败调 ``release_vault_claims`` 恢复
    批准；执行返回后调 ``complete_vault_claims``。finalize 后
    失败/崩溃 at-most-once，绝不 release 重跑。
    """
    if not vault_runtime_enabled() or not isinstance(args, dict) \
            or VAULT_REF_KEY not in args:
        return args, [], None, None, []
    try:
        refs = parse_vault_refs(args)
    except ValueError as exc:
        return None, [], None, {
            "success": False,
            "status": "forbidden",
            "error": f"保险库引用非法，拒绝执行：{exc}",
            "code": "vault_ref_invalid",
        }, []
    if not refs:
        return args, [], None, None, []
    from src.common.vault_value import vault_id as _vid
    agent = _vid(agent_id)
    if not agent:
        return None, [], None, {
            "success": False,
            "status": "forbidden",
            "error": "保险库取用需要员工身份（agent_id）绑定审批，"
                     "无身份拒绝执行",
            "code": "vault_agent_required",
            "vault_entry_id": refs[0]["entry_id"],
        }, []
    exec_args, secrets, error, claim_ids = inject_vault_refs_claimed(
        args, refs, agent_id=agent, space_id=space_id,
        tool_name=tool_name)
    if error is not None:
        return None, [], None, error, []
    return exec_args, secrets, [r["inject_as"] for r in refs], None, \
        claim_ids


def _claim_service():
    from src.gateway import vault as vault_mod

    return vault_mod._approval_service()


def release_vault_claims(claim_ids: List[str], *,
                         agent_id: str = "",
                         reason: str = "") -> List[str]:
    """补偿 release 一批 vault claim（批准恢复、重试复用同单）。

    best-effort：失败只记类型日志，租约过期懒对账兜底恢复，
    绝不因此把明文或异常文本带进日志。
    """
    from src.common.vault_value import vault_claim_ids, vault_code, vault_id
    ids = vault_claim_ids(claim_ids)
    agent_id = vault_id(agent_id)
    if not ids:
        return []
    try:
        released = _claim_service().release_approval_claims(
            ids, agent_id=agent_id or None,
            reason=vault_code(reason, "vault_claim_released"))
        return vault_claim_ids(released) \
            if isinstance(released, (list, tuple)) else []
    except Exception as exc:  # noqa: BLE001 - 对账兜底
        logger.warning(
            "vault claim release failed agent=%s: %s",
            agent_id, type(exc).__name__)
        return []


def complete_vault_claims(claim_ids: List[str], *,
                          agent_id: str = "") -> None:
    """执行返回后解除在途标记（finalize 后 at-most-once 收口）。"""
    from src.common.vault_value import vault_claim_ids, vault_id
    ids = vault_claim_ids(claim_ids)
    agent_id = vault_id(agent_id)
    if not ids:
        return
    try:
        _claim_service().complete_approval_claims(
            ids, agent_id=agent_id or None)
    except Exception as exc:  # noqa: BLE001 - 在途标记过期自清
        logger.warning(
            "vault claim complete failed agent=%s: %s",
            agent_id, type(exc).__name__)


def finalize_vault_claims(claim_ids: List[str], *,
                          agent_id: str = "") -> bool:
    """执行前批量 finalize（单事务全有全无）；False 绝不执行。"""
    return bool(finalize_vault_claims_detailed(
        claim_ids, agent_id=agent_id)["ok"])


def finalize_vault_claims_detailed(claim_ids: List[str], *,
                                   agent_id: str = "") -> Dict[str, Any]:
    """finalize 详细结果；故障 fail-closed outcome=unavailable。"""
    from src.common.vault_value import (
        vault_claim_ids, vault_finalize_result, vault_id)
    ids = vault_claim_ids(claim_ids)
    agent_id = vault_id(agent_id)
    if not ids:
        return {"ok": True, "outcome": "finalized", "states": {}}
    try:
        return vault_finalize_result(
            _claim_service().finalize_approval_claims_detailed(
                ids, agent_id=agent_id or None))
    except Exception as exc:  # noqa: BLE001 - fail-closed 不执行
        logger.warning(
            "vault claim finalize failed agent=%s: %s",
            agent_id, type(exc).__name__)
        return {"ok": False, "outcome": "unavailable", "states": {}}


def finalize_vault_execution(
    claim_ids: List[str], *,
    agent_id: str = "",
    space_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """执行前最后复核 + finalize：可执行返回 None，否则错误结果。

    claim 后被锁/员工迁 Space（space_id 给定时与实际 Space
    不等）/finalize 失败（租约过期已被对账恢复）一律 release
    全部认领、批准恢复不烧单，调用方绝不执行；重试同一操作
    复用原批准。错误结果绝不含明文。
    """
    from src.common.vault_value import vault_claim_ids, vault_id
    ids = vault_claim_ids(claim_ids)
    agent_id = vault_id(agent_id)
    if not ids:
        return None
    if space_id is not None and not vault_id(space_id):
        release_vault_claims(ids, agent_id=agent_id,
                             reason="vault_recheck_failed")
        return _forbidden("vault_unavailable", "")
    locked = False
    moved = False
    try:
        locked = vault_is_locked()
        moved = space_id is not None and bool(agent_id) and \
            current_agent_space(agent_id) != vault_id(space_id)
    except Exception as exc:  # noqa: BLE001 - 复核故障 fail-closed
        logger.warning(
            "vault pre-execute recheck failed agent=%s: %s",
            agent_id, type(exc).__name__)
        release_vault_claims(ids, agent_id=agent_id,
                             reason="vault_recheck_failed")
        return _forbidden("vault_unavailable", "")
    if locked or moved:
        release_vault_claims(ids, agent_id=agent_id,
                             reason="vault_recheck_failed")
        code = "vault_locked" if locked else "vault_space_moved"
        return _forbidden(code, "")
    detailed = finalize_vault_claims_detailed(ids, agent_id=agent_id)
    if not detailed["ok"]:
        # 仍 claimed 的同批 claim release 恢复（finalized 的
        # release 是 no-op，批准保持已消费恰好一次）。
        release_vault_claims(ids, agent_id=agent_id,
                             reason="vault_claim_finalize_failed")
        if detailed["outcome"] in ("already_finalized",
                                   "already_completed"):
            # 重复 finalize：执行权只发过一次（at-most-once），
            # 绝不第二次执行，也不冒充批准已恢复可复用。
            return {
                "success": False,
                "status": "forbidden",
                "code": "approval_claim_already_finalized",
                "error": ("保险库审批已 finalize（工具已执行或"
                          "执行中），重复提交不重复执行；如需再"
                          "执行请重新发起操作并重新审批。"),
                "claim_released": False,
            }
        return {
            "success": False,
            "status": "awaiting_approval",
            "code": "approval_claim_expired",
            "error": ("保险库审批认领已过期并恢复，工具未执行；"
                      "重试同一操作即可复用原批准。"),
            "claim_released": True,
        }
    return None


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
    from src.common.vault_value import vault_id as _vid
    agent = _vid(agent_id)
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
            from src.common.vault_value import vault_code
            return _forbidden(vault_code(code), entry_id)
    return None


def _awaiting_approval(vault_mod: Any, ref: Dict[str, str],
                       agent_id: str,
                       tool_name: str) -> Dict[str, Any]:
    """未批准：建/复用绑条目审批，暂停本次工具执行。"""
    from src.common.vault_value import vault_id, vault_text
    tool_name = vault_text(tool_name, cap=64)
    agent_id = vault_id(agent_id)
    try:
        req = vault_mod.request_entry_use_internal(
            ref["entry_id"], agent_id,
            purpose=f"工具 {tool_name} 执行时注入字段 {ref['field']}"
            if tool_name else "工具执行注入",
            actor="runtime")
        request_id = vault_id(req.get("approval_request_id")) or None \
            if isinstance(req, dict) else None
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
    from src.common.vault_value import vault_id
    request_id = vault_id(active.get("request_id")) or None \
        if isinstance(active, dict) else None
    return {
        "success": False,
        "status": "awaiting_approval",
        "code": "vault_use_claimed",
        "error": ("保险库条目使用已批准并在执行中，重复提交复用"
                  "同一审批单，不重复建卡；稍后重试同一操作即可。"),
        "approval_request_id": request_id,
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
    from src.common.vault_value import vault_code, vault_id
    code = vault_code(code)
    entry_id = vault_id(entry_id)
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
        "vault_agent_required": "保险库取用需要员工身份，拒绝取用",
    }
    return {
        "success": False,
        "status": "forbidden",
        "error": messages.get(code, "保险库取用被拒绝"),
        "code": code,
        "vault_entry_id": entry_id,
    }
