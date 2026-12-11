"""凭据库（Vault）HTTP 接口（`/v1/vault*`，控制台 v1.0 A7）。

用户级凭据条目：登录（login）、卡片（card）、联系人（contact）。
条目以 JSON 整体加密后存在本地加密 SecretStore
（``src.security.secret_store.LocalEncryptedSecretStore``，AES-GCM，
每条目一个 ``vault/entry/<id>`` 密钥名）——不依赖外部 HashiCorp
Vault 服务器，磁盘与日志中绝不出现任何明文凭据。

安全规则：
* 列表响应绝不含凭据值：密码全掩码、卡号只留末四位。
* 完整凭据只在单条 GET 由 Owner 取回。
* 全部端点 Owner 专属（非 Owner 403 ``not_owner``）；条目不存在 404。
"""

from __future__ import annotations

import json
import secrets
import string
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from .approvals import _is_root, _no_viewer, _principal

logger = logging.getLogger(__name__)

STORE_PREFIX = "vault/entry/"

ENTRY_TYPES = ("login", "card", "contact")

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


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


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
    if field_name == "password":
        return _MASKED_PASSWORD
    if field_name == "number":
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) >= _CARD_LAST4:
            return f"•••• •••• •••• {digits[-_CARD_LAST4:]}"
        return "••••"
    return value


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
    return {
        "id": entry["id"],
        "type": entry["type"],
        "label": entry["label"],
        "fields": fields,
        "created_at": entry["created_at"],
        "updated_at": entry["updated_at"],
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
    if not isinstance(entry, dict) or entry.get("id") != entry_id:
        raise HTTPException(
            status_code=500,
            detail={"code": "vault_entry_corrupt", "message": f"凭据条目损坏：{entry_id}"},
        )
    return entry


def _list_entries(store) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for name in store.list():
        if not name.startswith(STORE_PREFIX):
            continue
        entry = _load_entry(store, name[len(STORE_PREFIX):])
        if entry is not None:
            entries.append(entry)
    entries.sort(key=lambda e: (e.get("created_at", ""), e.get("id", "")), reverse=True)
    return entries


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


class VaultEntryUpdate(BaseModel):
    label: Optional[str] = Field(default=None, max_length=200)
    fields: Optional[Dict[str, Any]] = Field(default=None)


class GeneratePasswordRequest(BaseModel):
    """E24: typed body (was untyped Dict payload)."""

    length: Optional[int] = None


class PasswordStrengthRequest(BaseModel):
    """E24: typed body (was untyped Dict payload)."""

    password: str = ""


def password_strength(pw: str) -> Dict[str, Any]:
    """E6 532 strength: length + character classes, 0-4 score."""
    classes = sum([any(c.islower() for c in pw), any(c.isupper() for c in pw),
                   any(c.isdigit() for c in pw), any(not c.isalnum() for c in pw)])
    score = 0
    if len(pw) >= 8: score += 1
    if len(pw) >= 12: score += 1
    if classes >= 3: score += 1
    if len(pw) >= 16 and classes == 4: score += 1
    label = ["很弱", "弱", "一般", "强", "很强"][score]
    return {"score": score, "label": label, "length": len(pw), "classes": classes}

def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/vault", tags=["vault"])

    def _require_owner(viewer: Any) -> str:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能管理凭据库"},
            )
        return _principal(viewer)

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
        try:
            return store.get("vault/lock") == "1"
        except Exception:
            return False

    def _require_unlocked(store) -> None:
        if _locked(store):
            raise HTTPException(status_code=423, detail={"code": "vault_locked", "message": "凭据库已锁定，先解锁"})

    @router.get("/status")
    def vault_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_owner(viewer)
        return {"locked": _locked(_store_or_503())}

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
    def export_entries(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """E6 534: masked export only - secrets never leave in export."""
        _require_owner(viewer)
        store = _store_or_503(); _require_unlocked(store)
        entries = _list_entries(store)
        return {"kind": "jarvis.vault.export.v1", "masked": True,
                "entries": [_public_view(e, full=False) for e in entries],
                "total": len(entries)}

    @router.get("/entries")
    def list_entries(
        request: Request,
        type: Optional[str] = Query(default=None, max_length=20),
        q: str = Query(default="", max_length=100),
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_owner(viewer)
        if type is not None and type not in ENTRY_TYPES:
            raise HTTPException(
                status_code=422,
                detail={"code": "vault_bad_type", "message": f"未知条目类型：{type}"},
            )
        store = _store_or_503()
        _require_unlocked(store)
        entries = _list_entries(store)
        if q.strip():
            needle = q.strip().lower()
            entries = [e for e in entries if needle in str(e.get("label") or "").lower()
                       or needle in str((e.get("fields") or {}).get("username") or "").lower()
                       or needle in str((e.get("fields") or {}).get("url") or "").lower()]
        if type is not None:
            entries = [e for e in entries if e["type"] == type]
        return {
            "entries": [_public_view(e, full=False) for e in entries],
            "total": len(entries),
        }

    @router.post("/entries", status_code=201)
    def create_entry(
        payload: VaultEntryCreate,
        request: Request,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        entry_type = (payload.type or "").strip()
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
        store.set(_store_key(entry_id), json.dumps(entry, ensure_ascii=False))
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
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        _require_owner(viewer)
        store = _store_or_503()
        _require_unlocked(store)
        entry = _load_entry(store, entry_id)
        if entry is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "vault_entry_not_found", "message": f"凭据条目不存在：{entry_id}"},
            )
        return _public_view(entry, full=True)

    @router.patch("/entries/{entry_id}")
    def update_entry(
        entry_id: str,
        payload: VaultEntryUpdate,
        request: Request,
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        store = _store_or_503()
        entry = _load_entry(store, entry_id)
        if entry is None:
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
            entry["fields"].update(patch)
        entry["updated_at"] = _now_iso()
        store.set(_store_key(entry_id), json.dumps(entry, ensure_ascii=False))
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
        viewer: Any = Depends(dependency),
    ) -> Dict[str, Any]:
        owner = _require_owner(viewer)
        store = _store_or_503()
        entry = _load_entry(store, entry_id)
        if entry is None:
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

    return router
