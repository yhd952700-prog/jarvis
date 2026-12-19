"""External plugin lifecycle (FULLMARKS Step2 E16).

The plugin SDK surface: install -> register -> execute -> uninstall,
for *external* (third-party) plugins. This is deliberately separate
from the built-in kernel plugin registry (``src/kernels/plugin``,
in-process) and from skill packages (``src/gateway/skills.py``):

* install — validate ``manifest.json`` (id, version, entrypoint,
  declared tools, declared permissions), copy the package into the
  data dir, record the entrypoint SHA-256. Nothing is imported.
* register — re-verify the entrypoint hash, record the plugin's tools
  (duplicate tool names across plugins are refused), status becomes
  ``registered``. Registration still imports nothing.
* approve — Owner/admin only. First run requires approval (fail-closed,
  same rule as the skill sandbox). Network approval is a separate flag
  and is only meaningful when the manifest declares ``network: true``.
* execute — runs the entrypoint in the audit-hook sandbox
  (``external_plugin_sandbox``): reads confined to run dir + package
  dir + Python libraries, writes confined to run dir, no network
  unless declared AND approved, ctypes blocked. A sandbox refusal is
  a 403 (``sandbox_denied``), never a silent success.
* uninstall — removes the package dir and the registry record;
  executing afterwards is a 404.

Permissions are *declared* in the manifest and *enforced* by the
sandbox + the approve gate; a plugin cannot grant itself anything.
Allowed permissions: ``read_own_files``, ``write_run_dir``,
``network``. Anything else fails install (fail-closed).

Space binding (backend-five6): every record carries a real
``space_id`` derived server-side at install (explicit claim verified
against ``space_memberships`` via ``space_guard.require_space_context``
with admin roles; omitted claim derives the caller's unique admin-role
membership; root with no membership binds ``""`` global_legacy;
anything else fails closed ``space_required``). A manifest may not
self-report ``space_id``/``company_id`` and may not carry raw
credentials -- only a ``vault_ref`` declaration (shape-validated by
``src.ai.vault_runtime.parse_vault_refs``, never resolved here, no
secret material is stored). Storage is namespaced per Space, the same
plugin id may coexist in different Spaces, tool-name conflicts are
judged within one Space only, and every verb re-verifies the record's
Space (cross-Space is a neutral 404 with zero side effects; legacy
mutations are root-only).

Marketplace behaviour (listing / review / revenue share, roadmap
#675) is explicitly out of scope here — it follows commercialisation
(see ``docs/plugins/PLUGIN-SDK.md``). This module is the SDK + one
external plugin only.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.audit import emit as _audit_emit
from .external_plugin_sandbox import run_external_entrypoint
from .account_context import AccountContext, require_account_principal
from .policy import require_admin_principal, require_human_principal
from .space_guard import effective_space_scope, require_space_context
from .skill_runtime import _sha256_file, data_root

router = APIRouter(prefix="/v1/external-plugins", tags=["external-plugins"])

ALLOWED_PERMISSIONS = ("read_own_files", "write_run_dir", "network")
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_TOOL_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")

_lock = threading.Lock()

#: Manifest/params 里出现即拒的 raw 凭证键：凭证只许 vault_ref 引用。
_CREDENTIAL_KEYS = frozenset({
    "api_key", "apikey", "api-key", "secret", "client_secret", "token",
    "access_token", "refresh_token", "password", "passwd", "credential",
    "credentials", "private_key", "authorization",
})
#: Manifest 自报归属键：space 归属只由服务端推导，自报一律拒。
_SELF_REPORTED_SPACE_KEYS = frozenset({"space_id", "spaceId", "company_id"})
_SPACE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_-]{0,127}$")


def _plugins_root() -> Path:
    return Path(data_root()) / "external-plugins"


def _registry_path() -> Path:
    return _plugins_root() / "registry.json"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _load_registry() -> Dict[str, Any]:
    path = _registry_path()
    if not path.exists():
        return {"plugins": []}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (ValueError, OSError):
        return {"plugins": []}
    if not isinstance(data, dict) or not isinstance(data.get("plugins"), list):
        return {"plugins": []}
    return data


def _save_registry(data: Dict[str, Any]) -> None:
    root = _plugins_root()
    root.mkdir(parents=True, exist_ok=True)
    tmp = root / "registry.json.tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(tmp, _registry_path())


def _public(record: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "plugin_id": record["id"],
        "name": record["name"],
        "version": record["version"],
        "description": record.get("description", ""),
        "status": record["status"],
        "entrypoint": record["entrypoint"],
        "tools": list(record.get("tools") or []),
        "permissions": list(record.get("permissions") or []),
        "network": bool(record.get("network")),
        "approved": bool(record.get("approved")),
        "approved_network": bool(record.get("approved_network")),
        "entrypoint_sha256": record.get("entrypoint_sha256", ""),
        "installed_at": record.get("installed_at", ""),
        "approved_at": record.get("approved_at", ""),
        "space_id": str(record.get("space_id") or ""),
        "vault_ref": record.get("vault_ref"),
    }


def _err(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status, detail={"code": code, "message": message}
    )


def _record_space(record: Dict[str, Any]) -> str:
    return str(record.get("space_id") or "")


def _derive_install_space(context: AccountContext,
                          claimed: Optional[str]) -> str:
    """安装归属服务端推导（唯一权威 space_guard/company_space）。

    显式 space_id：验本人 membership 且 admin 级角色（root 子树可见
    等效 owner），非成员/假 Space 中性 404。省略：本人唯一 admin 级
    membership 推导；root 无 membership 绑 global_legacy ""；其余
    （无/多义）fail-closed 400 space_required，绝不猜、绝不默认全局。
    """
    from src.company_space import SPACE_ADMIN_ROLES, get_company_space_store

    cleaned = str(claimed or "").strip()
    if cleaned:
        require_space_context(context, cleaned, SPACE_ADMIN_ROLES)
        return cleaned
    try:
        memberships = get_company_space_store().list_memberships(
            context.principal)
    except Exception:
        memberships = []
    admin_spaces = [str(m["space_id"]) for m in memberships
                    if m.get("role") in SPACE_ADMIN_ROLES]
    if len(admin_spaces) == 1:
        return admin_spaces[0]
    if not admin_spaces and context.is_root:
        return ""
    raise _err(400, "space_required",
               "无法推导插件的 Space 归属：请带 space_id 指明你有管理"
               "角色的 Space。")


def _guard_record(context: AccountContext, record: Dict[str, Any],
                  *, mutate: bool) -> None:
    """记录级 Space 复核：跨 Space 中性 404、角色不足 403、零副作用。

    真 Space 记录验本人 membership（动词须 admin 级）；legacy ""
    记录动词 root-only（成员不得动全局插件），读沿 global_legacy
    口径。"""
    from src.company_space import SPACE_ADMIN_ROLES

    space_id = _record_space(record)
    if space_id:
        require_space_context(
            context, space_id, SPACE_ADMIN_ROLES if mutate else None)
    elif mutate and not context.is_root:
        raise _err(404, "plugin_not_found", "没有找到外部插件。")


def _find_guarded(data: Dict[str, Any], plugin_id: str,
                  context: AccountContext, claimed: Optional[str],
                  *, mutate: bool) -> Dict[str, Any]:
    """按 id(+claimed space) 找记录并复核归属。

    claimed 与记录不一致、跨 Space、无此插件同形中性 404（不泄漏
    存在性）；同 id 多 Space 且未指明 fail-closed 400 space_required。
    """
    candidates = [r for r in data.get("plugins", [])
                  if str(r.get("id") or "") == plugin_id]
    if claimed is not None:
        wanted = str(claimed).strip()
        candidates = [r for r in candidates
                      if _record_space(r) == wanted]
    if not candidates:
        raise _err(404, "plugin_not_found",
                   f"没有找到外部插件「{plugin_id}」。")
    if len(candidates) > 1:
        raise _err(400, "space_required",
                   "同 id 插件存在于多个 Space，请带 space_id 指明。")
    record = candidates[0]
    _guard_record(context, record, mutate=mutate)
    return record


def _reject_raw_credentials(value: Any, where: str) -> None:
    """递归拒 raw 凭证键（凭证只许 vault_ref，且本面不解析 vault_ref）。"""
    if isinstance(value, dict):
        for key, item in value.items():
            lowered = str(key).lower()
            if lowered in _CREDENTIAL_KEYS:
                raise _err(400, "credential_must_use_vault_ref",
                           f"{where} 不得携带 raw 凭证键「{key}」："
                           "凭证只许 vault_ref 引用。")
            if lowered == "vault_ref":
                raise _err(400, "credential_must_use_vault_ref",
                           f"{where} 的 vault_ref 须经保险库批准通道"
                           "解析，插件执行面不解析、不透传。")
            _reject_raw_credentials(item, where)
    elif isinstance(value, list):
        for item in value:
            _reject_raw_credentials(item, where)


def _validate_manifest(raw: Any) -> Dict[str, Any]:
    """Strict manifest validation; anything unknown fails install."""
    if not isinstance(raw, dict):
        raise ValueError("manifest.json 必须是 JSON 对象。")
    self_reported = _SELF_REPORTED_SPACE_KEYS & set(raw)
    if self_reported:
        raise ValueError(
            "manifest 不得自报 Space 归属（"
            + ", ".join(sorted(self_reported))
            + "）：space_id 只由服务端按 membership 推导。")
    raw_credentials = _CREDENTIAL_KEYS & {str(k).lower() for k in raw}
    if raw_credentials:
        raise ValueError(
            "manifest 不得携带 raw 凭证（"
            + ", ".join(sorted(raw_credentials))
            + "）：凭证只许 vault_ref 引用。")
    vault_ref = None
    if "vault_ref" in raw:
        from src.ai.vault_runtime import parse_vault_refs

        refs = parse_vault_refs({"vault_ref": raw["vault_ref"]})
        vault_ref = refs[0] if isinstance(raw["vault_ref"], dict) else refs
    plugin_id = str(raw.get("id") or "")
    if not _ID_RE.match(plugin_id):
        raise ValueError(
            "manifest.id 非法：只允许小写字母/数字/下划线/连字符，首字符须为字母或数字。"
        )
    name = str(raw.get("name") or "").strip()
    if not name:
        raise ValueError("manifest.name 不能为空。")
    version = str(raw.get("version") or "").strip()
    if not version:
        raise ValueError("manifest.version 不能为空。")
    entrypoint = str(raw.get("entrypoint") or "")
    if (
        not entrypoint.endswith(".py")
        or os.path.isabs(entrypoint)
        or ".." in Path(entrypoint).parts
    ):
        raise ValueError("manifest.entrypoint 必须为包内的相对 .py 路径。")
    tools = raw.get("tools")
    if not isinstance(tools, list) or not tools:
        raise ValueError("manifest.tools 至少声明一个工具。")
    clean_tools: List[Dict[str, str]] = []
    seen: set = set()
    for tool in tools:
        if not isinstance(tool, dict):
            raise ValueError("manifest.tools 每一项必须是对象。")
        tool_name = str(tool.get("name") or "")
        if not _TOOL_RE.match(tool_name):
            raise ValueError(f"工具名 {tool_name!r} 非法：只允许小写字母/数字/下划线。")
        if tool_name in seen:
            raise ValueError(f"工具名 {tool_name!r} 在 manifest 内重复。")
        seen.add(tool_name)
        clean_tools.append(
            {
                "name": tool_name,
                "description": str(tool.get("description") or ""),
            }
        )
    permissions = raw.get("permissions") or []
    if not isinstance(permissions, list) or any(
        p not in ALLOWED_PERMISSIONS for p in permissions
    ):
        raise ValueError(
            "manifest.permissions 只允许："
            + ", ".join(ALLOWED_PERMISSIONS)
            + "；未知权限一律拒绝安装。"
        )
    network = raw.get("network", False)
    if not isinstance(network, bool):
        raise ValueError("manifest.network 必须是布尔值。")
    if network and "network" not in permissions:
        raise ValueError("manifest.network 为 true 时 permissions 须包含 network。")
    return {
        "id": plugin_id,
        "name": name,
        "version": version,
        "description": str(raw.get("description") or ""),
        "entrypoint": entrypoint,
        "tools": clean_tools,
        "permissions": list(permissions),
        "network": network,
        "vault_ref": vault_ref,
    }


def _check_no_symlinks(source: Path) -> None:
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"插件包内不允许符号链接：{path.name}。")


class InstallRequest(BaseModel):
    """Install from a local package directory (no URL download)."""

    source_dir: str = Field(..., min_length=1, description="本机插件包目录绝对路径")
    space_id: Optional[str] = Field(
        default=None, max_length=200,
        description="目标 Space（服务端验 membership；省略时按唯一 "
                    "admin 级 membership 推导，推导不出 fail-closed）")


class ApproveRequest(BaseModel):
    """Owner approval for first run; network is a separate flag."""

    network: bool = Field(default=False, description="是否同时批准联网")


class ExecuteRequest(BaseModel):
    """Run one declared tool of a registered + approved plugin."""

    tool: str = Field(..., min_length=1)
    params: Dict[str, Any] = Field(default_factory=dict)


@router.get("")
def list_external_plugins(
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """List installed external plugins in the caller's Space scope.

    Scope 口径与全站一致（effective_space_scope）：带 space_id 验
    membership 只看该 Space；省略 root 全见、成员只看 global_legacy。
    """
    scope = effective_space_scope(context, space_id)
    with _lock:
        data = _load_registry()
    plugins = [_public(r) for r in data.get("plugins", [])
               if scope is None or _record_space(r) == scope]
    return {"total": len(plugins), "plugins": plugins}


@router.get("/{plugin_id}")
def get_external_plugin(
    plugin_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    with _lock:
        record = _find_guarded(_load_registry(), plugin_id, context,
                               space_id, mutate=False)
        public = _public(record)
    return {"plugin": public}


@router.post("", status_code=201)
def install_external_plugin(
    body: InstallRequest,
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Install: validate + derive Space + copy + hash. Imports nothing.

    Space 推导在拷贝前完成：推导/校验失败零副作用（不落目录不落记录）。
    """
    source = Path(body.source_dir)
    if not source.is_absolute() or not source.is_dir():
        raise _err(400, "bad_source_dir", "source_dir 必须是本机已存在的插件包目录。")
    manifest_path = source / "manifest.json"
    if not manifest_path.is_file():
        raise _err(400, "manifest_missing", "插件包内缺少 manifest.json。")
    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest = _validate_manifest(raw)
    except ValueError as exc:
        raise _err(400, "manifest_invalid", str(exc)) from exc
    entry_path = source / manifest["entrypoint"]
    if not entry_path.is_file():
        raise _err(400, "entrypoint_missing",
                   f"入口脚本 {manifest['entrypoint']} 不在包内。")
    try:
        _check_no_symlinks(source)
    except ValueError as exc:
        raise _err(400, "manifest_invalid", str(exc)) from exc
    space_id = _derive_install_space(context, body.space_id)
    segment = space_id or "_global_legacy"
    if not _SPACE_SEGMENT_RE.match(segment):
        raise _err(400, "space_required", "Space 标识非法，拒绝安装。")
    with _lock:
        data = _load_registry()
        if any(str(r.get("id") or "") == manifest["id"]
               and _record_space(r) == space_id
               for r in data.get("plugins", [])):
            raise _err(409, "plugin_exists",
                       f"插件「{manifest['id']}」已安装，先卸载再重装。")
        dest = _plugins_root() / segment / manifest["id"]
        if dest.exists():
            raise _err(409, "plugin_exists",
                       f"插件目录「{manifest['id']}」已存在，先卸载再重装。")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, dest, symlinks=False)
        record = {
            **manifest,
            "space_id": space_id,
            "status": "installed",
            "approved": False,
            "approved_network": False,
            "entrypoint_sha256": _sha256_file(str(dest / manifest["entrypoint"])),
            "install_dir": str(dest),
            "installed_at": _now_iso(),
            "approved_at": "",
        }
        data.setdefault("plugins", []).append(record)
        _save_registry(data)
    _audit_emit(
        "v10.external_plugin.installed", module="src.gateway.external_plugins",
        actor=principal, plugin_id=record["id"], version=record["version"],
        space_id=space_id,
    )
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/register")
def register_external_plugin(
    plugin_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Register: re-verify hash + record tools. Still imports nothing."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        if record["status"] == "registered":
            return {"plugin": _public(record)}
        if record["status"] != "installed":
            raise _err(409, "bad_status",
                       f"插件状态为 {record['status']}，不能注册。")
        entry_path = Path(record["install_dir"]) / record["entrypoint"]
        if not entry_path.is_file():
            raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
        current_sha = _sha256_file(str(entry_path))
        if current_sha != record.get("entrypoint_sha256"):
            raise _err(409, "hash_mismatch",
                       "入口脚本与安装时记录的哈希不一致，请重新安装。")
        wanted = {t["name"] for t in record.get("tools") or []}
        for other in data.get("plugins", []):
            if (other["id"] == plugin_id
                    or other.get("status") != "registered"
                    or _record_space(other) != _record_space(record)):
                continue
            clash = wanted & {t["name"] for t in other.get("tools") or []}
            if clash:
                raise _err(409, "tool_conflict",
                           f"工具名冲突：{sorted(clash)} 已被插件「{other['id']}」注册。")
        record["status"] = "registered"
        _save_registry(data)
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/approve")
def approve_external_plugin(
    plugin_id: str,
    body: ApproveRequest,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Owner approval for first run. Network approval needs a declaration."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        if record["status"] != "registered":
            raise _err(409, "not_registered", "插件须先注册才能批准运行。")
        if body.network and not record.get("network"):
            raise _err(400, "network_not_declared",
                       "插件未在 manifest 中声明 network，不能批准联网。")
        record["approved"] = True
        record["approved_network"] = bool(body.network)
        record["approved_at"] = _now_iso()
        _save_registry(data)
    _audit_emit(
        "v10.external_plugin.approved", module="src.gateway.external_plugins",
        actor=principal, plugin_id=record["id"], network=bool(body.network),
        space_id=_record_space(record),
    )
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/execute")
def execute_external_plugin(
    plugin_id: str,
    body: ExecuteRequest,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Execute one declared tool, sandboxed. Unapproved/unregistered refuse.

    Space 复核与凭证门都在执行前：跨 Space/角色不足/raw 凭证参数
    一律拒绝且零执行。"""
    _reject_raw_credentials(body.params, "execute params")
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        snapshot = dict(record)
    if snapshot["status"] != "registered":
        raise _err(409, "not_registered", "插件尚未注册，不能执行。")
    if not snapshot.get("approved"):
        raise _err(403, "approval_required",
                   "首次运行须先经机主/管理员批准（fail-closed）。")
    tool_names = {t["name"] for t in snapshot.get("tools") or []}
    if body.tool not in tool_names:
        raise _err(404, "tool_not_found",
                   f"插件「{plugin_id}」没有声明工具「{body.tool}」。")
    entry_path = Path(snapshot["install_dir"]) / snapshot["entrypoint"]
    if not entry_path.is_file():
        raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
    current_sha = _sha256_file(str(entry_path))
    if current_sha != snapshot.get("entrypoint_sha256"):
        raise _err(409, "hash_mismatch",
                   "入口脚本与安装时记录的哈希不一致，请重新安装。")
    allow_network = bool(snapshot.get("network")) and bool(
        snapshot.get("approved_network")
    )
    try:
        result = run_external_entrypoint(
            plugin_id=plugin_id,
            package_dir=snapshot["install_dir"],
            script_rel=snapshot["entrypoint"],
            params={"tool": body.tool, "params": body.params},
            allow_network=allow_network,
            requester=principal,
        )
    except ValueError as exc:
        raise _err(409, "run_refused", str(exc)) from exc
    _audit_emit(
        "v10.external_plugin.executed", module="src.gateway.external_plugins",
        actor=principal, plugin_id=plugin_id, tool=body.tool,
        space_id=_record_space(snapshot),
        status=result["status"], outcome=(
            "success" if result["status"] == "ok" else "deny"
        ),
    )
    if result["status"] == "sandbox_denied":
        raise _err(403, "sandbox_denied",
                   "沙箱拒绝执行：插件试图越界（读/写运行目录与包目录之外、"
                   "未批准的联网、或加载原生库）。" + (result["stderr"] or "")[-300:])
    if result["status"] != "ok":
        raise _err(502, "plugin_failed",
                   f"插件执行失败（{result['status']}）："
                   + (result["summary"] or result["stderr"] or "")[-300:])
    return {
        "plugin_id": plugin_id,
        "space_id": _record_space(snapshot),
        "tool": body.tool,
        "result": result["result"],
        "summary": result["summary"],
        "duration_ms": result["duration_ms"],
        "run_id": result["run_id"],
        "network_allowed": result["network_allowed"],
    }


@router.delete("/{plugin_id}")
def uninstall_external_plugin(
    plugin_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_admin_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Uninstall: remove package dir + registry record (this Space only)."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        record_space = _record_space(record)
        data["plugins"] = [
            r for r in data.get("plugins", [])
            if not (r["id"] == plugin_id
                    and _record_space(r) == record_space)]
        _save_registry(data)
        install_dir = Path(record["install_dir"])
        root = _plugins_root().resolve()
        try:
            inside = install_dir.resolve().is_relative_to(root)
        except (OSError, RuntimeError):
            inside = False
        if install_dir.exists() and inside and install_dir.resolve() != root:
            shutil.rmtree(install_dir, ignore_errors=True)
    _audit_emit(
        "v10.external_plugin.uninstalled", module="src.gateway.external_plugins",
        actor=principal, plugin_id=plugin_id, space_id=record_space,
    )
    return {"uninstalled": plugin_id, "space_id": record_space}


__all__ = ["router"]
