"""凭据库（Vault）HTTP 接口（`/v1/vault*`，控制台 v1.0 A7）。

用户级凭据条目：登录（login）、卡片（card，UI「支付」）、联系人（contact）、
环境密钥（env）。UI 分类名 payment 是 card 的别名，落盘统一 canonical type。
条目以 JSON 整体加密后存在本地加密 SecretStore
（``src.security.secret_store.LocalEncryptedSecretStore``，AES-GCM，
每条目一个 ``vault/entry/<id>`` 密钥名）——不依赖外部 HashiCorp
Vault 服务器，磁盘与日志中绝不出现任何明文凭据。

安全规则：
* 列表响应绝不含凭据值：密码全掩码、卡号只留末四位。
* 完整凭据只在单条 GET 由 Owner 取回（旧控制台「查看完整/自动填充」能力，
  审计 + no-store）；设置保险库 UI 与列表/导出永不回显明文。
* Bot 使用条目须 Hughes 审批：POST /entries/{id}/use-requests 只建
  permission_center 保留边界（credential）审批请求，绝不回明文；批准后
  Bot runtime（src/ai/vault_runtime.py，_execute_tool 注入接点）经服务端
  内部 resolve_entry_fields_for_approved_use 一次性消费绑条目+Space 的
  审批才解析，明文只进工具执行内存，绝不回聊天/前端/日志。
* 全部端点 Owner 专属（非 Owner 403 ``not_owner``）；条目不存在 404。
"""

from __future__ import annotations

import json
import secrets
import string
import logging
import uuid
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from ..common.filter_value import normalize_filter_text
from ..common.vault_value import (
    vault_actor, vault_effective_space, vault_fields, vault_id,
    vault_lock_locked, vault_owner_space, vault_purpose, vault_rows)
from ..common.query_text import contains_folded, fold_query
from .idempotency import idempotent_response

from .approvals import (
    _no_viewer,
    require_root_principal,
)
from src._time import utc_now_iso_z_seconds as _now_iso

logger = logging.getLogger(__name__)

STORE_PREFIX = "vault/entry/"

ENTRY_TYPES = ("login", "card", "contact", "env")

# UI 四类 <-> canonical type（payment 只是 card 的展示名，不另存一份）
TYPE_ALIASES = {"payment": "card"}
CATEGORY_OF = {"login": "login", "card": "payment", "contact": "contact", "env": "env"}


def canonical_type(raw: str) -> str:
    t = raw.strip() if isinstance(raw, str) else ""
    return TYPE_ALIASES.get(t, t)


# 各类型字段：secret=True 的字段只在单条 GET 出现完整值。
FIELD_SPECS: Dict[str, List[Dict[str, Any]]] = {
    "login": [
        {"name": "username", "required": True, "secret": False},
        {"name": "password", "required": True, "secret": True},
        {"name": "url", "required": False, "secret": False},
        {"name": "notes", "required": False, "secret": False},
    ],
    "card": [
        {"name": "cardholder", "required": False, "secret": False},
        {"name": "number", "required": True, "secret": True},
        {"name": "expiry", "required": False, "secret": False},
        {"name": "notes", "required": False, "secret": False},
    ],
    "env": [
        {"name": "name", "required": True, "secret": False},
        {"name": "value", "required": True, "secret": True},
        {"name": "notes", "required": False, "secret": False},
    ],
    "contact": [
        {"name": "name", "required": True, "secret": False},
        {"name": "phone", "required": False, "secret": False},
        {"name": "email", "required": False, "secret": False},
        {"name": "address", "required": False, "secret": False},
        {"name": "notes", "required": False, "secret": False},
    ],
}

# 卡号掩码时保留的末位位数；密码掩码不透露长度。
_MASKED_PASSWORD = "••••••••"
_CARD_LAST4 = 4


def _get_store():
    """本地加密 SecretStore（测试时 monkeypatch 本函数注入隔离 store）。"""
    from src.security.secret_store import get_secret_store

    return get_secret_store()


def _audit(action: str, *, principal_id: str, details: Dict[str, Any]) -> None:
    """写审计（绝不含凭据值：只记 id/type/label）。"""
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            principal_id or "system",
            AuditScope.L1,
            "ok",
            {"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮凭据库接口
        logger.warning("vault audit failed: %s", action)


def _mask_secret(field_name: str, value: str) -> str:
    if not isinstance(value, str):
        return _MASKED_PASSWORD
    if field_name in ("password", "value"):
        return _MASKED_PASSWORD
    if field_name == "number":
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) >= _CARD_LAST4:
            return f"•••• •••• •••• {digits[-_CARD_LAST4:]}"
        return "••••"
    return value


def _entry_ownership(entry: Dict[str, Any]) -> Dict[str, Any]:
    """条目归属标签（无明文）。旧条目无 space_id = global_legacy，
    全局可见但明确标注未隔离，绝不冒充已隔离。"""
    from src.security.secret_store import ownership_view
    return ownership_view({
        "space_id": entry.get("space_id"),
        "company_id": entry.get("company_id"),
        "agent_id": entry.get("agent_id"),
    } if entry.get("space_id") else None)


def _visible_to_space(entry: Dict[str, Any], space_id: Optional[str]) -> bool:
    """space_id=None 为 Owner 不限域视图；给定 Space 时跨 Space
    条目不可见，旧无归属条目全局可见（带 global_legacy 标注）。"""
    if space_id is None:
        return True
    owner_space = vault_owner_space(entry.get("space_id"))
    if owner_space is None:
        return False
    return not owner_space or owner_space == space_id


def _normalize_ownership_fields(space_id, company_id, agent_id):
    from src.security.secret_store import normalize_ownership
    try:
        return normalize_ownership({
            "space_id": space_id, "company_id": company_id,
            "agent_id": agent_id})
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={
            "code": "vault_bad_ownership", "message": str(exc)}) from exc


def _validate_ownership_write(space_id, company_id, agent_id):
    """显式归属赋值校验：形态 422 + Space/员工真实存在且同 Space（不存在/跨 Space 404、
    company 配对不一致 403，与 workbench 口径一致）。须在任何
    mutation 前调用，拒绝零落库。label-only patch 等保留既有
    归属的路径不走此校验（删 Space 不锁死编辑，Owner 可解绑）。"""
    meta = _normalize_ownership_fields(space_id, company_id, agent_id)
    if meta:
        from src.company_space import (
            IsolationError, assert_ownership_space_exists)
        try:
            assert_ownership_space_exists(meta)
        except LookupError as exc:
            if str(exc) == "agent_not_found":
                raise HTTPException(status_code=404, detail={
                    "code": "agent_not_found",
                    "message": "找不到该员工，或员工不在该 Space"}) from None
            raise HTTPException(status_code=404, detail={
                "code": "company_or_space_not_found",
                "message": "找不到该公司/Space"}) from None
        except IsolationError as exc:
            raise HTTPException(status_code=403, detail={
                "code": "space_isolation", "message": str(exc)}) from exc
    return meta


def _check_space_query(space_id) -> None:
    """查询 Space 上下文必须真实存在，否则 404——假 Space 不得借
    global_legacy 全局可见读/改/删旧条目。省略=Owner 全部空间
    管理视图（本面 Owner 专属，逐条标注归属，保留不限域）。"""
    if space_id:
        from .space_guard import require_existing_space
        require_existing_space(space_id)


def _store_set_entry(store, entry: Dict[str, Any]) -> None:
    """写条目并同步 secret_store 归属 sidecar（仅 id，无明文）。
    旧式注入 store 不支持 ownership kwarg 时退回普通写，条目内
    归属字段仍在加密 JSON 内生效。"""
    meta = _normalize_ownership_fields(
        entry.get("space_id"), entry.get("company_id"),
        entry.get("agent_id"))
    raw = json.dumps(entry, ensure_ascii=False)
    try:
        store.set(_store_key(entry["id"]), raw, ownership=meta)
    except TypeError:
        store.set(_store_key(entry["id"]), raw)


def _public_view(entry: Dict[str, Any], *, full: bool) -> Dict[str, Any]:
    """列表/创建/修改用掩码视图；单条 GET 用 full=True 的完整视图。"""
    specs = FIELD_SPECS[entry["type"]]
    fields: Dict[str, Any] = {}
    for spec in specs:
        value = entry["fields"].get(spec["name"], "")
        if spec["secret"] and not full:
            fields[spec["name"]] = _mask_secret(spec["name"], str(value))
        else:
            fields[spec["name"]] = value
    secret_present = any(
        str(entry["fields"].get(spec["name"]) or "").strip()
        for spec in specs if spec["secret"]
    )
    return {
        "id": entry["id"],
        "type": entry["type"],
        "category": CATEGORY_OF.get(entry["type"], entry["type"]),
        "secret_present": secret_present,
        "label": entry["label"],
        "fields": fields,
        "created_at": entry["created_at"],
        "updated_at": entry["updated_at"],
        "ownership": _entry_ownership(entry),
    }


def _store_key(entry_id: str) -> str:
    return f"{STORE_PREFIX}{entry_id}"


def _load_entry(store, entry_id: str) -> Optional[Dict[str, Any]]:
    try:
        raw = store.get(_store_key(entry_id))
    except Exception as exc:  # noqa: BLE001 - 损坏/不可读即 fail-closed
        from src.security.secret_store import SecretBackendUnavailable

        raise SecretBackendUnavailable(f"vault entry unreadable: {entry_id}") from exc
    if raw is None:
        return None
    try:
        entry = json.loads(raw)
    except Exception as exc:  # noqa: BLE001 - 损坏记录不返回半截数据
        raise HTTPException(
            status_code=500,
            detail={"code": "vault_entry_corrupt", "message": f"凭据条目损坏：{entry_id}"},
        ) from exc
    # 形状校验：未知 type / fields 非 dict / 时间戳非 str 等损坏形状
    # 在此统一判 corrupt，而不是让 _public_view/排序抛 KeyError/
    # AttributeError/TypeError 把整个列表打成无码 500。
    _spec_names = {sp["name"] for sp in FIELD_SPECS.get(
        entry.get("type"), [])} if isinstance(entry, dict) else set()
    if (
        not isinstance(entry, dict)
        or entry.get("id") != entry_id
        or not vault_id(entry_id)
        or entry.get("type") not in FIELD_SPECS
        or not isinstance(entry.get("fields"), dict)
        or any(k not in _spec_names or not isinstance(v, str)
               or len(v) > 2000
               for k, v in entry.get("fields", {}).items())
        or not isinstance(entry.get("label", ""), str)
        or len(entry.get("label", "")) > 1000
        or not isinstance(entry.get("created_at", ""), str)
        or not isinstance(entry.get("updated_at", ""), str)
        or any(vault_owner_space(entry.get(k)) is None
               for k in ("space_id", "company_id", "agent_id"))
    ):
        raise HTTPException(
            status_code=500,
            detail={"code": "vault_entry_corrupt", "message": f"凭据条目损坏：{entry_id}"},
        )
    return entry


def _list_entries(store, corrupt_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """列条目；单条损坏隔离跳过并（给了 corrupt_ids 时）明示其 id，
    不拖垮其余完好条目，也不静默隐藏。后端整体不可读
    （SecretBackendUnavailable）仍上抛 fail-closed，不冒充空列表。"""
    entries: List[Dict[str, Any]] = []
    names = store.list()
    for name in names if isinstance(names, (list, tuple)) else []:
        if not isinstance(name, str) or not name.startswith(STORE_PREFIX):
            continue
        entry_id = name[len(STORE_PREFIX):]
        try:
            entry = _load_entry(store, entry_id)
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, dict) else {}
            if detail.get("code") != "vault_entry_corrupt":
                raise
            if corrupt_ids is not None:
                corrupt_ids.append(entry_id)
            continue
        if entry is not None:
            entries.append(entry)
    entries.sort(
        key=lambda e: (str(e.get("created_at", "")), str(e.get("id", ""))),
        reverse=True)
    return entries


def find_env_entry_ids(names: List[str],
                       space_id: Optional[str] = None) -> Dict[str, str]:
    """secret_name -> env 型条目 id 的引用解析（不回明文、不消费审批）。

    终端 secret_provider 的引用面：变量名引用 fields.name 相同的 env
    条目。跨 Space 条目明确 vault_entry_other_space（不冒充不存在）；
    同 Space 重名 vault_env_name_ambiguous；无条目
    vault_entry_not_found；锁定 vault_locked。一律 PermissionError(code)。
    批准校验仍由 claim 链（preflight/claim_entry_use）负责，本函数
    只做名字到条目的定位。
    """
    if not isinstance(names, (list, tuple)) or not names \
            or len(names) > 64 or any(
                not isinstance(n, str) or not n.strip()
                or len(n.strip()) > 128
                or any(ord(ch) < 32 for ch in n) for n in names) \
            or (space_id is not None and not vault_id(space_id)):
        raise PermissionError("vault_env_names_invalid")
    store = _get_store()
    if vault_locked():
        raise PermissionError("vault_locked")
    entries = [e for e in _list_entries(store) if e.get("type") == "env"]
    resolved: Dict[str, str] = {}
    for name in names:
        wanted = name.strip()
        matches = [e for e in entries
                   if str((e.get("fields") or {}).get("name") or "") == wanted]
        visible = [e for e in matches if _visible_to_space(e, space_id)]
        if len(visible) > 1:
            raise PermissionError("vault_env_name_ambiguous")
        if visible:
            resolved[wanted] = str(visible[0]["id"])
        elif matches:
            raise PermissionError("vault_entry_other_space")
        else:
            raise PermissionError("vault_entry_not_found")
    return resolved


def _validate_fields(entry_type: str, fields: Dict[str, Any], *, partial: bool) -> Dict[str, str]:
    """只收本类型已知字段；新建时必填字段缺失 → 422。"""
    specs = {spec["name"]: spec for spec in FIELD_SPECS[entry_type]}
    cleaned: Dict[str, str] = {}
    for name, value in (fields or {}).items():
        if name not in specs:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_unknown_field", "message": f"未知字段：{name}"},
            )
        if value is None:
            value = ""
        if not isinstance(value, str):
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_field", "message": f"字段须为字符串：{name}"},
            )
        if specs[name]["secret"] and "•" in value:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_masked_secret",
                        "message": f"字段 {name} 是掩码占位，不是真凭据，拒绝存入"},
            )
        if len(value) > 2000:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_field", "message": f"字段过长：{name}"},
            )
        cleaned[name] = value
    if not partial:
        for spec in FIELD_SPECS[entry_type]:
            if spec["required"] and not cleaned.get(spec["name"], "").strip():
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "vault_missing_field",
                        "message": f"缺少必填字段：{spec['name']}",
                    },
                )
    return cleaned


class VaultEntryCreate(BaseModel):
    type: str = Field(..., max_length=20)
    label: str = Field(..., min_length=1, max_length=200)
    fields: Dict[str, Any] = Field(default_factory=dict)
    space_id: Optional[str] = Field(default=None, max_length=200)
    company_id: Optional[str] = Field(default=None, max_length=200)
    agent_id: Optional[str] = Field(default=None, max_length=200)


class VaultEntryUpdate(BaseModel):
    label: Optional[str] = Field(default=None, max_length=200)
    fields: Optional[Dict[str, Any]] = Field(default=None)
    # 显式传 space_id="" 解绑回 global_legacy；不传保持原归属。
    space_id: Optional[str] = Field(default=None, max_length=200)
    company_id: Optional[str] = Field(default=None, max_length=200)
    agent_id: Optional[str] = Field(default=None, max_length=200)


class VaultImportRequest(BaseModel):
    entries: List[Any] = Field(default_factory=list)
    space_id: Optional[str] = Field(default=None, max_length=200)
    company_id: Optional[str] = Field(default=None, max_length=200)
    agent_id: Optional[str] = Field(default=None, max_length=200)


class VaultUseRequest(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=200)
    purpose: str = Field(default="", max_length=500)


class GeneratePasswordRequest(BaseModel):
    """E24: typed body (was untyped Dict payload)."""

    length: Optional[int] = None


class PasswordStrengthRequest(BaseModel):
    """E24: typed body (was untyped Dict payload)."""

    password: str = Field(default="", max_length=4096)


def password_strength(pw: str) -> Dict[str, Any]:
    """E6 532 strength: length + character classes, 0-4 score."""
    if not isinstance(pw, str):
        pw = ""
    pw = pw[:4096]
    classes = sum([any(c.islower() for c in pw), any(c.isupper() for c in pw),
                   any(c.isdigit() for c in pw), any(not c.isalnum() for c in pw)])
    score = 0
    if len(pw) >= 8:
        score += 1
    if len(pw) >= 12:
        score += 1
    if classes >= 3:
        score += 1
    if len(pw) >= 16 and classes == 4:
        score += 1
    label = ["很弱", "弱", "一般", "强", "很强"][score]
    return {"score": score, "label": label, "length": len(pw), "classes": classes}


# Bot 使用审批在 permission_center 里的固定坐标（credential=保留边界，
# 只有 Hughes 能批；runtime_gate 消费同一坐标的一次性批准凭据）。
USE_CATEGORY = "data_management"
USE_ACTION = "read"
USE_OPERATION = "credential"


def _approval_service():
    """permission_center 单例（与审批卡 UI 同一服务；测试可 monkeypatch）。"""
    from .permission_center_api import get_service

    return get_service()


def _resource_of(entry_id: str) -> str:
    """审批绑定坐标：批准只对这一条条目有效（批 A 不能取 B）。"""
    return f"vault/entry/{entry_id}"


def _agent_space_id(agent_id: str) -> str:
    """员工当前 Space（workbench bots.space_id）；jarvis 本体/查不到为空串。

    只读判定用，不回显。读失败回空串：申请与消费同口径，跨 Space
    移动后旧批准因 Space 不等而失效（fail-closed 方向）。
    """
    try:
        from src.workbench.store import get_workbench_store

        bot = get_workbench_store().get_bot_unscoped(agent_id)
        if type(bot) is not dict:
            return ""
        return vault_id(bot.get("space_id"))
    except Exception:  # noqa: BLE001
        return ""


def agent_space_id(agent_id: str) -> str:
    """员工当前 Space 的公开只读口径（网关建单绑定校验用）。

    保险库审批绑的是这个实际 Space，不是调用方自报的 Space；
    自报与实际不等时建单方应直接拒绝，而不是建一张永远消费
    不了的审批单反复暂停。
    """
    return _agent_space_id(agent_id)


def _entry_space_denied(entry: Dict[str, Any], effective_space: str) -> bool:
    """条目绑了 Space 而取用 Space 不同（含无 Space）即拒绝；
    旧无归属条目仍走原审批链（全局，标注未隔离）。"""
    owner_space = vault_owner_space(entry.get("space_id"))
    if owner_space is None:
        return True
    return bool(owner_space) and owner_space != effective_space


def _deny_bot_use(entry_id: str, agent_id: str, code: str,
                  entry: Optional[Dict[str, Any]] = None) -> PermissionError:
    """拒绝审计只记谁/哪条/结果，绝不记明文。"""
    _audit("vault.entry.bot_use", principal_id=agent_id,
           details={"entry_id": entry_id,
                    "entry_type": (entry or {}).get("type"),
                    "label": (entry or {}).get("label"),
                    "result": "denied", "reason": code})
    return PermissionError(code)


def resolve_entry_fields_for_approved_use(
        entry_id: str, agent_id: str,
        space_id: Optional[str] = None) -> Dict[str, str]:
    """服务端内部 plain 消费（无 HTTP 路由；执行面已全 claim 化，
    本函数无生产调用方，仅保留兼容/测试核对未消费，勿新接）。

    必须先有 Hughes 批准且未消费、绑本条目（resource）且申请时
    Space 与当前 Space 全等的 credential 审批，消费成功才解析；
    未批/待批/已消费（重放）/过期/跨员工/跨 Space/保险库锁定
    一律 PermissionError 且不回明文。space_id 由 runtime 调用方
    传本轮会话 Space；None 时按员工当前 Space 判定。
    明文只回给服务端调用方（工具执行内存），绝不经 HTTP 回浏览器。
    """
    store = _get_store()
    locked = _locked_value(store)
    if locked:
        raise _deny_bot_use(entry_id, agent_id, "vault_locked")
    entry = _load_entry(store, entry_id)
    if entry is None:
        raise _deny_bot_use(entry_id, agent_id, "vault_entry_not_found")
    effective_space = _agent_space_id(agent_id) if space_id is None \
        else vault_effective_space(space_id)
    if effective_space is None or _entry_space_denied(entry, effective_space):
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_entry_other_space", entry)
    consumed = _approval_service().consume_approved_request(
        agent_id, USE_CATEGORY, USE_ACTION, USE_OPERATION,
        resource=_resource_of(entry_id), space_id=effective_space)
    if type(consumed) is not dict:
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_use_not_approved", entry)
    _audit("vault.entry.bot_use", principal_id=agent_id,
           details={"entry_id": entry_id, "entry_type": entry["type"],
                    "label": entry["label"], "result": "ok",
                    "approval_request_id": consumed.get("request_id")})
    return dict(entry["fields"])


def preflight_bot_use(entry_id: str, agent_id: str,
                      space_id: Optional[str] = None,
                      fields: Optional[List[str]] = None) -> Optional[str]:
    """取用预检（不消费审批、不回明文）：多引用注入先全预检，
    避免前一条批准已消费、后一条才失败白烧批准。

    返回 None=可解析；否则拒绝 code（vault_locked /
    vault_entry_not_found / vault_field_not_found /
    vault_use_not_approved）。批准存在性按绑条目+Space+未消费+
    未过期判定，与消费口径一致（竞态下消费仍是最终判据）。
    """
    store = _get_store()
    locked = _locked_value(store)
    if locked:
        return "vault_locked"
    entry = _load_entry(store, entry_id)
    if entry is None:
        return "vault_entry_not_found"
    judged_fields = vault_fields(fields)
    if judged_fields is None or any(
            f not in entry["fields"] for f in judged_fields):
        return "vault_field_not_found"
    effective_space = _agent_space_id(agent_id) if space_id is None \
        else vault_effective_space(space_id)
    if effective_space is None or _entry_space_denied(entry, effective_space):
        return "vault_entry_other_space"
    resource = _resource_of(entry_id)
    svc = _approval_service()
    try:
        # 崩溃遗留 claim 先对账恢复，批准复用不烧不丢。
        svc.reconcile_expired_claims()
    except Exception:  # noqa: BLE001
        pass
    try:
        approved = svc.list_approval_requests(
            agent_id=agent_id, status="approved")
    except Exception:  # noqa: BLE001 - 查不到即未批准，fail-closed
        return "vault_use_not_approved"
    claimed = False
    for req in vault_rows(approved):
        if req.get("resource") != resource:
            continue
        if vault_owner_space(req.get("space_id")) != effective_space:
            continue
        if req.get("consumed_at"):
            # 已被在途调用 claim：重复提交复用同单，不建新单。
            try:
                if svc.active_claim_for_request(
                        req["request_id"]) is not None:
                    claimed = True
            except Exception:  # noqa: BLE001
                pass
            continue
        from src.common.expiry import iso_expired

        if iso_expired(req.get("expires_at")):
            continue
        return None
    return "vault_use_claimed" if claimed else "vault_use_not_approved"


def _locked_value(store) -> bool:
    """锁读面唯一口径：读失败/垃圾锁值一律锁定 fail-closed。"""
    # nosemgrep: jarvis-swallow-exception-return-success
    # 结辩：except 的 True 是「已锁定」不是成功哨兵——读失败按锁定处理
    # (fail-closed)，调用方据此拒绝使用保险库，不是谎报成功。
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        return vault_lock_locked(store.get("vault/lock"))
    except Exception:  # noqa: BLE001
        return True


def vault_locked() -> bool:
    """保险库锁定态只读口径（聊天 claim 后执行前复核用）。"""
    # nosemgrep: jarvis-swallow-exception-return-success
    # 结辩：同 _locked_value，except 的 True 表示锁定 (fail-closed)，
    # 不是成功哨兵。
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        return _locked_value(_get_store())
    except Exception:  # noqa: BLE001
        return True


def active_use_claim(entry_id: str, agent_id: str,
                     space_id: Optional[str] = None
                     ) -> Optional[Dict[str, Any]]:
    """本条目批准的在途 claim（重复提交复用同单号用）。"""
    effective_space = _agent_space_id(agent_id) if space_id is None \
        else vault_effective_space(space_id)
    if effective_space is None:
        return None
    svc = _approval_service()
    try:
        svc.reconcile_expired_claims()
        approved = svc.list_approval_requests(
            agent_id=agent_id, status="approved")
    except Exception:  # noqa: BLE001
        return None
    resource = _resource_of(entry_id)
    for req in vault_rows(approved):
        if req.get("resource") != resource:
            continue
        if vault_owner_space(req.get("space_id")) != effective_space:
            continue
        if not req.get("consumed_at"):
            continue
        try:
            claim = svc.active_claim_for_request(req["request_id"])
        except Exception:  # noqa: BLE001
            claim = None
        if type(claim) is dict and vault_id(claim.get("claim_id")) \
                and vault_id(req.get("request_id")):
            return {"request_id": req["request_id"],
                    "claim_id": claim["claim_id"],
                    "state": claim.get("state")
                    if isinstance(claim.get("state"), str) else ""}
    return None


def claim_entry_use(entry_id: str, agent_id: str,
                    space_id: Optional[str] = None,
                    verify_agent_space: bool = False
                    ) -> Dict[str, Any]:
    """认领保险库批准并解析明文字段（聊天两单 claim 路径）。

    与 resolve_entry_fields_for_approved_use 同校验口径（锁/
    条目/Space/绑条目批准），区别是批准只 claim 占位：调用方
    工具执行前与工具 claim 批量 finalize；任一失败 release
    恢复批准。claim 后复核锁/条目/Space/员工实际 Space
    （verify_agent_space 时会话 Space 须等于员工当前 Space，
    迁 Space 竞态在此拦截并 release，不烧单）。失败抛
    PermissionError(code)，且不留 claim。明文只回服务端内存。
    """
    store = _get_store()
    if vault_locked():
        raise _deny_bot_use(entry_id, agent_id, "vault_locked")
    entry = _load_entry(store, entry_id)
    if entry is None:
        raise _deny_bot_use(entry_id, agent_id, "vault_entry_not_found")
    effective_space = _agent_space_id(agent_id) if space_id is None \
        else vault_effective_space(space_id)
    if effective_space is None:
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_entry_other_space", entry)
    if verify_agent_space \
            and _agent_space_id(agent_id) != effective_space:
        raise _deny_bot_use(entry_id, agent_id, "vault_space_moved", entry)
    if _entry_space_denied(entry, effective_space):
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_entry_other_space", entry)
    svc = _approval_service()
    claimed = svc.claim_approved_request(
        agent_id, USE_CATEGORY, USE_ACTION, USE_OPERATION,
        kind="vault", resource=_resource_of(entry_id),
        space_id=effective_space)
    if claimed is None:
        # 在途 claim 与未批准区分：重复提交复用同单不建新单。
        if active_use_claim(entry_id, agent_id,
                            space_id=effective_space) is not None:
            raise _deny_bot_use(entry_id, agent_id,
                                "vault_use_claimed", entry)
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_use_not_approved", entry)
    if type(claimed) is not dict or not vault_id(claimed.get("claim_id")):
        raise _deny_bot_use(entry_id, agent_id,
                            "vault_use_not_approved", entry)
    claim_id = claimed["claim_id"]
    # claim 后复核：竞态被锁/条目删/迁 Space 一律 release 恢复。
    entry_after = _load_entry(store, entry_id)
    moved = verify_agent_space \
        and _agent_space_id(agent_id) != effective_space
    if vault_locked() or entry_after is None or moved \
            or _entry_space_denied(entry_after, effective_space):
        try:
            svc.release_approval_claims(
                [claim_id], agent_id=agent_id,
                reason="vault_claim_recheck_failed")
        except Exception:  # noqa: BLE001 - 对账兜底恢复
            pass
        code = ("vault_locked" if vault_locked() else
                "vault_entry_not_found" if entry_after is None else
                "vault_space_moved" if moved else
                "vault_entry_other_space")
        raise _deny_bot_use(entry_id, agent_id, code, entry_after)
    _audit("vault.entry.bot_use", principal_id=agent_id,
           details={"entry_id": entry_id,
                    "entry_type": entry_after["type"],
                    "label": entry_after["label"], "result": "ok",
                    "approval_request_id": claimed.get("request_id"),
                    "claim_id": claim_id})
    return {"fields": dict(entry_after["fields"]),
            "claim_id": claim_id,
            "approval_request_id": claimed.get("request_id"),
            "claim_expires_at": claimed.get("claim_expires_at")}


def request_entry_use_internal(entry_id: str, agent_id: str,
                               purpose: str = "",
                               actor: str = "") -> Dict[str, Any]:
    """服务端内部建 Bot 使用审批（HTTP use-requests 与 runtime 共用）。

    只建绑条目+申请时 Space 的 credential 保留边界审批，绝不回
    明文；同员工同条目已有待批请求时复用，不重复刷审批卡。
    条目不存在/锁定抛 PermissionError（code 同 resolve 口径）。
    """
    store = _get_store()
    locked = _locked_value(store)
    if locked:
        raise PermissionError("vault_locked")
    entry = _load_entry(store, entry_id)
    if entry is None:
        raise PermissionError("vault_entry_not_found")
    agent_id = vault_id(agent_id)
    if not agent_id:
        raise PermissionError("vault_agent_invalid")
    space_id = _agent_space_id(agent_id)
    if _entry_space_denied(entry, space_id):
        raise PermissionError("vault_entry_other_space")
    svc = _approval_service()
    resource = _resource_of(entry_id)
    try:
        pending = svc.list_approval_requests(
            agent_id=agent_id, status="pending")
    except Exception:  # noqa: BLE001 - 查不到待批就新建，不假装复用
        pending = []
    for req in vault_rows(pending):
        if req.get("resource") == resource and \
                vault_owner_space(req.get("space_id")) == space_id:
            return {"status": "pending_approval", "entry_id": entry_id,
                    "agent_id": agent_id,
                    "approval_request_id": req.get("request_id"),
                    "reserved_boundary": True, "reused": True}
    purpose = vault_purpose(purpose)
    # 审计真实操作者：调用方透传账号/Bot，未透传时记申请 Bot 本人。
    actor = vault_actor(actor, f"bot:{agent_id}")
    req = svc.create_approval_request(
        agent_id=agent_id,
        title=f"Bot 使用保险库条目「{entry['label']}」待审批",
        category=USE_CATEGORY, action=USE_ACTION,
        operation_type=USE_OPERATION,
        # Raw entry_id hex in detail randomly reads secret-shaped
        # to detail judgement and kills the request; resource
        # already binds the entry, detail stays human text.
        detail=(f"条目类型 {entry['type']}；"
                f"用途：{purpose or '未填写'}；"
                "批准后仅放行一次，明文不经浏览器回显。"),
        actor=actor, resource=resource, space_id=space_id)
    if type(req) is not dict:
        req = {}
    _audit("vault.entry.use_request", principal_id=actor,
           details={"entry_id": entry_id, "entry_type": entry["type"],
                    "label": entry["label"], "agent_id": agent_id,
                    "approval_request_id": req.get("request_id")})
    return {"status": "pending_approval", "entry_id": entry_id,
            "agent_id": agent_id,
            "approval_request_id": req.get("request_id"),
            "reserved_boundary": True, "reused": False}


def _normalize_import_item(item: Any) -> Dict[str, Any]:
    """导入条目归一：canonical 形 {type,label,fields} 与 UI 扁平形
    {cat,title,account,secret,...} 都收；校验在调用方走 _validate_fields。"""
    if not isinstance(item, dict):
        raise HTTPException(status_code=422, detail={
            "code": "vault_import_bad_item", "message": "导入条目须为对象"})
    _raw_type = item.get("type") or item.get("cat") \
        or item.get("category") or "login"
    entry_type = canonical_type(_raw_type)
    if entry_type not in ENTRY_TYPES:
        raise HTTPException(status_code=422, detail={
            "code": "vault_bad_type", "message": "未知条目类型"})
    _raw_label = item.get("label") or item.get("title") or ""
    if not isinstance(_raw_label, str):
        raise HTTPException(status_code=422, detail={
            "code": "vault_bad_label", "message": "label 须为文本"})
    label = _raw_label.strip()
    raw_fields = item.get("fields")
    if isinstance(raw_fields, dict):
        fields = dict(raw_fields)
    else:
        def pick(*keys: str) -> str:
            for k in keys:
                v = item.get(k)
                if isinstance(v, str) and v.strip():
                    return v
            return ""
        if entry_type == "login":
            fields = {"username": pick("username", "account"),
                      "password": pick("password", "secret"),
                      "url": pick("url"), "notes": pick("notes")}
        elif entry_type == "card":
            fields = {"cardholder": pick("cardholder", "account"),
                      "number": pick("number", "secret"),
                      "expiry": pick("expiry"), "notes": pick("notes")}
        elif entry_type == "env":
            fields = {"name": pick("name", "account", "title"),
                      "value": pick("value", "secret", "password"),
                      "notes": pick("notes")}
        else:
            fields = {"name": pick("name", "account", "title"),
                      "phone": pick("phone"), "email": pick("email"),
                      "address": pick("address"), "notes": pick("notes")}
        fields = {k: v for k, v in fields.items() if v}
    if not label:
        _fn = fields.get("name")
        label = _fn.strip() if isinstance(_fn, str) else ""
    if not label:
        raise HTTPException(status_code=422, detail={
            "code": "vault_bad_label", "message": "label 不能为空"})
    return {"type": entry_type, "label": label[:200],
            "fields": _validate_fields(entry_type, fields, partial=False)}


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/vault", tags=["vault"])

    def _require_owner(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能管理凭据库")

    def _store_or_503():
        from src.security.secret_store import SecretBackendUnavailable

        try:
            return _get_store()
        except SecretBackendUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={"code": "vault_unavailable", "message": f"凭据库不可用：{exc}"},
            ) from exc

    def _locked(store) -> bool:
        return _locked_value(store)

    def _require_unlocked(store) -> None:
        if _locked(store):
            raise HTTPException(status_code=423, detail={"code": "vault_locked", "message": "凭据库已锁定，先解锁"})

    @router.get("/status")
    def vault_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        store = _store_or_503()
        locked = _locked(store)
        # OS 钥匙串状态（keyring 单出口）：只报可用性/后端名/降级
        # 原因，绝不摊 KEK 明文或条目名；前端保险库行单通道消费。
        from src.common.os_keyring import os_keyring_status

        return {"locked": locked,
                "total": None if locked else len(_list_entries(store)),
                "os_keyring": os_keyring_status()}

    @router.post("/lock")
    def vault_lock(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        _store_or_503().set("vault/lock", "1")
        _audit("vault.lock", principal_id=owner, details={})
        return {"locked": True}

    @router.post("/unlock")
    def vault_unlock(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        store = _store_or_503()
        try:
            store.delete("vault/lock")
        except Exception:
            store.set("vault/lock", "0")
        _audit("vault.unlock", principal_id=owner, details={})
        return {"locked": False}

    @router.post("/generate-password")
    def generate_password(payload: Optional[GeneratePasswordRequest] = None, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 531: server-side strong password generation (not stored)."""
        _require_owner(viewer)
        length = 20
        if payload is not None and payload.length:
            length = max(12, min(64, int(payload.length)))
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
        while True:
            pw = "".join(secrets.choice(alphabet) for _ in range(length))
            if (any(c.islower() for c in pw) and any(c.isupper() for c in pw)
                    and any(c.isdigit() for c in pw) and any(not c.isalnum() for c in pw)):
                break
        return {"password": pw, "length": length, "strength": password_strength(pw)}

    @router.post("/strength")
    def check_strength(payload: PasswordStrengthRequest, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 532: password strength scoring (password not stored/logged)."""
        _require_owner(viewer)
        return password_strength(str(payload.password or ""))

    @router.get("/export")
    def export_entries(
            space_id: Optional[str] = Query(default=None, max_length=200),
            viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 534: masked export only - secrets never leave in export."""
        _require_owner(viewer)
        _check_space_query(space_id)
        store = _store_or_503()
        _require_unlocked(store)
        corrupt_ids: List[str] = []
        entries = [e for e in _list_entries(store, corrupt_ids)
                   if _visible_to_space(e, space_id)]
        return {"kind": "jarvis.vault.export.v1", "masked": True,
                "entries": [_public_view(e, full=False) for e in entries],
                "total": len(entries),
                "corrupt_entry_ids": corrupt_ids}

    @router.get("/entries")
    def list_entries(
        request: Request,
        type: Optional[str] = Query(default=None, max_length=20),
        q: str = Query(default="", max_length=100),
        space_id: Optional[str] = Query(default=None, max_length=200),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_owner(viewer)
        _check_space_query(space_id)
        type = normalize_filter_text(type)
        if type is not None:
            type = canonical_type(type.casefold())
        if type is not None and type not in ENTRY_TYPES:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_type", "message": f"未知条目类型：{type}"},
            )
        store = _store_or_503()
        _require_unlocked(store)
        corrupt_ids: List[str] = []
        entries = [e for e in _list_entries(store, corrupt_ids)
                   if _visible_to_space(e, space_id)]
        if q.strip():
            needle = fold_query(q)
            entries = [e for e in entries if contains_folded(e.get("label"), needle)
                       or contains_folded((e.get("fields") or {}).get("username"), needle)
                       or contains_folded((e.get("fields") or {}).get("url"), needle)
                       or contains_folded((e.get("fields") or {}).get("name"), needle)]
        if type is not None:
            entries = [e for e in entries if e["type"] == type]
        return {
            "entries": [_public_view(e, full=False) for e in entries],
            "total": len(entries),
            "corrupt_entry_ids": corrupt_ids,
        }

    @router.post("/entries", status_code=201)
    def create_entry(
        payload: VaultEntryCreate,
        request: Request,
        viewer: Any = Depends(dependency),
        idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
    ) -> Dict[str, Any]:
        """建保险库条目（Idempotency-Key 同键同体只建一条；fields
        全量 sha256 进指纹，明文永不落幂等库）。"""
        import hashlib as _hashlib
        import json as _json
        fp_body = {
            "type": payload.type, "label": payload.label,
            "space_id": payload.space_id, "company_id": payload.company_id,
            "agent_id": payload.agent_id,
            "fields_sha256": _hashlib.sha256(_json.dumps(
                payload.fields, sort_keys=True, ensure_ascii=False,
                default=str).encode("utf-8")).hexdigest(),
        }
        return idempotent_response(
            _require_owner(viewer), idempotency_key, "POST",
            "/v1/vault/entries", fp_body, 201,
            lambda: _create_entry_once(payload, request, viewer))

    def _create_entry_once(
        payload: VaultEntryCreate,
        request: Request,
        viewer: Any,
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        entry_type = canonical_type(payload.type or "")
        if entry_type not in ENTRY_TYPES:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_type", "message": f"未知条目类型：{entry_type}"},
            )
        label = (payload.label or "").strip()
        if not label:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_label", "message": "label 不能为空"},
            )
        fields = _validate_fields(entry_type, payload.fields, partial=False)
        store = _store_or_503()
        _require_unlocked(store)
        meta = _validate_ownership_write(
            payload.space_id, payload.company_id, payload.agent_id)
        entry_id = uuid.uuid4().hex
        now = _now_iso()
        entry = {
            "id": entry_id,
            "type": entry_type,
            "label": label,
            "fields": fields,
            "created_at": now,
            "updated_at": now,
        }
        if meta:
            entry.update(meta)
        _store_set_entry(store, entry)
        _audit(
            "vault.entry.create",
            principal_id=owner,
            details={"entry_id": entry_id, "entry_type": entry_type, "label": label},
        )
        return _public_view(entry, full=False)

    @router.get("/entries/{entry_id}")
    def get_entry(
        entry_id: str,
        request: Request,
        response: Response,
        space_id: Optional[str] = Query(default=None, max_length=200),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        _check_space_query(space_id)
        response.headers["Cache-Control"] = "no-store"
        store = _store_or_503()
        _require_unlocked(store)
        entry = _load_entry(store, entry_id)
        if entry is None or not _visible_to_space(entry, space_id):
            raise HTTPException(
                status_code=404,
                detail={"code": "vault_entry_not_found", "message": f"凭据条目不存在：{entry_id}"},
            )
        _audit("vault.entry.reveal", principal_id=owner,
               details={"entry_id": entry_id, "entry_type": entry["type"],
                        "label": entry["label"]})
        return _public_view(entry, full=True)

    @router.patch("/entries/{entry_id}")
    def update_entry(
        entry_id: str,
        payload: VaultEntryUpdate,
        request: Request,
        space_id: Optional[str] = Query(default=None, max_length=200),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        _check_space_query(space_id)
        store = _store_or_503()
        _require_unlocked(store)
        entry = _load_entry(store, entry_id)
        if entry is None or not _visible_to_space(entry, space_id):
            raise HTTPException(
                status_code=404,
                detail={"code": "vault_entry_not_found", "message": f"凭据条目不存在：{entry_id}"},
            )
        if payload.label is not None:
            label = payload.label.strip()
            if not label:
                raise HTTPException(
                    status_code=422,
                    detail={"code": "vault_bad_label", "message": "label 不能为空"},
                )
            entry["label"] = label
        if payload.fields is not None:
            patch = _validate_fields(entry["type"], payload.fields, partial=True)
            secret_names = {sp["name"] for sp in FIELD_SPECS[entry["type"]] if sp["secret"]}
            # 空密钥 = 不修改（编辑表单留空），绝不把已存凭据清掉。
            patch = {k: v for k, v in patch.items()
                     if not (k in secret_names and not v.strip())}
            entry["fields"].update(patch)
        if "space_id" in payload.model_fields_set:
            meta = _validate_ownership_write(
                payload.space_id, payload.company_id, payload.agent_id)
            for field in ("space_id", "company_id", "agent_id"):
                entry.pop(field, None)
            if meta:
                entry.update(meta)
        entry["updated_at"] = _now_iso()
        _store_set_entry(store, entry)
        _audit(
            "vault.entry.update",
            principal_id=owner,
            details={"entry_id": entry_id, "entry_type": entry["type"], "label": entry["label"]},
        )
        return _public_view(entry, full=False)

    @router.delete("/entries/{entry_id}")
    def delete_entry(
        entry_id: str,
        request: Request,
        space_id: Optional[str] = Query(default=None, max_length=200),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        _check_space_query(space_id)
        store = _store_or_503()
        _require_unlocked(store)
        entry = _load_entry(store, entry_id)
        if entry is None or not _visible_to_space(entry, space_id):
            raise HTTPException(
                status_code=404,
                detail={"code": "vault_entry_not_found", "message": f"凭据条目不存在：{entry_id}"},
            )
        store.delete(_store_key(entry_id))
        _audit(
            "vault.entry.delete",
            principal_id=owner,
            details={"entry_id": entry_id, "entry_type": entry["type"], "label": entry["label"]},
        )
        return {"deleted": True, "id": entry_id}

    @router.post("/import")
    def import_entries(payload: VaultImportRequest,
                       viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """JSON 导入走后端加密存储：逐条校验，合格条目加密落盘，
        不合格逐条报告（只报字段名/原因，绝不回显明文）；掩码占位拒绝。"""
        owner = _require_owner(viewer)
        if len(payload.entries) > 200:
            raise HTTPException(status_code=422, detail={
                "code": "vault_import_too_many",
                "message": "一次最多导入 200 条"})
        store = _store_or_503()
        _require_unlocked(store)
        # 归属整批前置校验：Space 不存在整批拒绝、零条目落库，
        # 不许导一半才发现归属假绑定。
        meta = _validate_ownership_write(
            payload.space_id, payload.company_id, payload.agent_id)
        imported: List[Dict[str, Any]] = []
        skipped: List[Dict[str, Any]] = []
        for idx, item in enumerate(payload.entries):
            try:
                norm = _normalize_import_item(item)
            except HTTPException as exc:
                detail = exc.detail if isinstance(exc.detail, dict) else {}
                skipped.append({"index": idx,
                                "code": detail.get("code", "vault_import_bad_item"),
                                "message": detail.get("message", "条目不合格")})
                continue
            entry_id = uuid.uuid4().hex
            now = _now_iso()
            entry = {"id": entry_id, "type": norm["type"],
                     "label": norm["label"], "fields": norm["fields"],
                     "created_at": now, "updated_at": now}
            if meta:
                entry.update(meta)
            _store_set_entry(store, entry)
            imported.append(_public_view(entry, full=False))
        _audit("vault.import", principal_id=owner,
               details={"imported": len(imported), "skipped": len(skipped)})
        return {"imported": len(imported), "skipped": skipped,
                "entries": imported}

    @router.post("/entries/{entry_id}/use-requests", status_code=201)
    def request_entry_use(entry_id: str, payload: VaultUseRequest,
                          viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """Bot 使用条目先建 Hughes 审批（保留边界 credential）。

        只回审批状态，绝不回明文；批准后 Bot runtime 经服务端
        claim_entry_use 认领绑条目+Space 的审批、执行前 finalize
        取用（src/ai/vault_runtime.py 注入接点，聊天与旁路同
        口径）。"""
        owner = _require_owner(viewer)
        _store_or_503()
        try:
            result = request_entry_use_internal(
                entry_id, payload.agent_id.strip(),
                purpose=payload.purpose or "", actor=owner)
        except PermissionError as exc:
            code = str(exc)
            status = 423 if code == "vault_locked" else 404
            raise HTTPException(status_code=status, detail={
                "code": code,
                "message": "凭据库已锁定，先解锁" if status == 423
                else f"凭据条目不存在：{entry_id}"}) from exc
        except Exception as exc:  # noqa: BLE001 - 审批链不可用明示，不假装已批
            code = getattr(exc, "code", "vault_approval_unavailable")
            status = 404 if code in ("not_found", "agent_not_found") else 503
            raise HTTPException(status_code=status, detail={
                "code": code,
                "message": f"审批请求未建立：{exc}"}) from exc
        result.pop("reused", None)
        return result

    return router
