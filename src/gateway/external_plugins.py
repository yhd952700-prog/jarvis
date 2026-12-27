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
``src.ai.vault_runtime.parse_vault_refs``; no secret material is
stored). Storage is namespaced per Space, the same
plugin id may coexist in different Spaces, tool-name conflicts are
judged within one Space only, and every verb re-verifies the record's
Space (cross-Space is a neutral 404 with zero side effects; legacy
mutations are root-only).

Vault execution (backend-five7): a declared ``vault_ref`` is resolved
at execute time through the existing credential approval chain
(``src.ai.vault_runtime`` claim/finalize/complete, bound to entry +
Space + employee) -- no second approval store. The execute caller
names the employee via ``agent_id``; that employee's actual Space
must equal the plugin's Space. Missing/mismatched identity, locked
vault, cross-Space entry, or an in-flight claim all fail closed with
zero execution and no approval burned; unapproved creates/reuses the
bound credential approval and pauses (``awaiting_approval``). Plugin
gates (registered/approved/tool/hash) run before any vault claim, so
a plugin-side refusal never burns a vault approval. Plaintext goes
only into the sandbox child environment as
``JARVIS_VAULT_<INJECT_AS>`` -- never into params/``input.json``,
the registry, approval detail, audit, logs, or the HTTP response
(plugin output is scrubbed before return).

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
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.audit import emit as _audit_emit
from .external_plugin_sandbox import run_external_entrypoint
from .account_context import (
    AccountContext,
    require_account_principal,
    require_write_account_principal,
)
from .policy import require_human_principal
from .space_guard import effective_space_scope, require_space_context
from .skill_runtime import _sha256_file, data_root
from src._time import utc_now_iso_z as _now_iso
from src.common.bool_value import parse_bool
from src.common.sandbox_value import true_flag
from src.common.plugin_value import (
    label_or_empty, permissions_or_empty, text_or_empty,
    tool_names_or_empty, tools_or_empty, vault_ref_or_none,
)
from src.common.uninstall_value import (
    uninstall_dir_target,
    uninstall_plugin_record,
    uninstall_text,
)

router = APIRouter(prefix="/v1/external-plugins", tags=["external-plugins"])

# 动词门形态（CI H片B）：路由层只验已认证真人，授权权威是 handler
# 内的 Space 角色复核（_derive_install_space / _guard_record：
# 真 Space 须 admin 级 membership、viewer 403、跨 Space 中性 404、
# legacy 全局记录 root-only）。require_admin_principal 已收紧为
# 「admin 声称 + 活树 root」（backend-five24/25），而 Space owner
# 的真实签发 token 不带全局 admin 声称——用它作路由门会把自己
# Space 的插件管理全挡死（five6/five7/five8 共 21 例 CI 红同根）。
# 无 Space admin 角色者在此门后仍被 handler fail-closed 挡住，
# 不新增任何可达面。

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
    # Stored-row read surface (plugin-check-b): one bad row never
    # crashes the list, bare tools/permissions never split into
    # characters, containers never ride to the frontend.
    if not isinstance(record, dict):
        record = {}
    return {
        "plugin_id": label_or_empty(record.get("id"), 200),
        "name": label_or_empty(record.get("name")),
        "version": label_or_empty(record.get("version")),
        "description": text_or_empty(record.get("description")),
        "status": label_or_empty(record.get("status"), 64),
        "entrypoint": label_or_empty(record.get("entrypoint"), 200),
        "tools": tools_or_empty(record.get("tools")),
        "permissions": permissions_or_empty(
            record.get("permissions"), ALLOWED_PERMISSIONS),
        "network": true_flag(record.get("network")),
        "approved": parse_bool(record.get("approved")),
        "approved_network": true_flag(record.get("approved_network")),
        "entrypoint_sha256": label_or_empty(
            record.get("entrypoint_sha256"), 128),
        "installed_at": label_or_empty(record.get("installed_at"), 64),
        "approved_at": label_or_empty(record.get("approved_at"), 64),
        "space_id": label_or_empty(record.get("space_id"), 200),
        "vault_ref": vault_ref_or_none(record.get("vault_ref")),
    }


def _err(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status, detail={"code": code, "message": message}
    )


def _record_space(record: Dict[str, Any]) -> str:
    if not isinstance(record, dict):
        return "\x00invalid-record"
    space = record.get("space_id", "")
    judged = uninstall_text(space, allow_empty=True)
    return judged if judged is not None else "\x00invalid-record"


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
                  if isinstance(r, dict) and r.get("id") == plugin_id
                  and uninstall_text(r.get("id")) is not None]
    if claimed is not None:
        wanted = claimed.strip() if isinstance(claimed, str) else "\x00invalid"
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
    """递归拒 raw 凭证键（params 只许普通参数；vault_ref 只许
    manifest 声明、execute 时经批准链解析，params 内出现即拒）。"""
    if isinstance(value, dict):
        for key, item in value.items():
            lowered = str(key).lower()
            if lowered in _CREDENTIAL_KEYS:
                raise _err(400, "credential_must_use_vault_ref",
                           f"{where} 不得携带 raw 凭证键「{key}」："
                           "凭证只许 vault_ref 引用。")
            if lowered == "vault_ref":
                raise _err(400, "credential_must_use_vault_ref",
                           f"{where} 的 vault_ref 不得随调用传入："
                           "只许 manifest 声明，execute 时经保险库"
                           "批准通道解析注入子进程 env。")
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
        # inject_as 落子进程 env 名 JARVIS_VAULT_<大写>：大小写不敏感
        # 重复会在 env 面碰撞（Windows env 更不分大小写），安装即拒。
        lowered = [r["inject_as"].lower() for r in refs]
        if len(set(lowered)) != len(lowered):
            raise ValueError(
                "vault_ref.inject_as 大小写不敏感重复：env 注入名会碰撞。")
        vault_ref = refs[0] if isinstance(raw["vault_ref"], dict) else refs
    plugin_id = raw.get("id") if isinstance(raw.get("id"), str) else ""
    if not _ID_RE.match(plugin_id):
        raise ValueError(
            "manifest.id 非法：只允许小写字母/数字/下划线/连字符，首字符须为字母或数字。"
        )
    name = raw.get("name").strip() if isinstance(raw.get("name"), str) else ""
    if not name:
        raise ValueError("manifest.name 不能为空。")
    version = raw.get("version").strip() if isinstance(raw.get("version"), str) else ""
    if not version:
        raise ValueError("manifest.version 不能为空。")
    entrypoint = raw.get("entrypoint") if isinstance(raw.get("entrypoint"), str) else ""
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
        tool_name = tool.get("name") if isinstance(tool.get("name"), str) else ""
        if not _TOOL_RE.match(tool_name):
            raise ValueError(f"工具名 {tool_name!r} 非法：只允许小写字母/数字/下划线。")
        if tool_name in seen:
            raise ValueError(f"工具名 {tool_name!r} 在 manifest 内重复。")
        seen.add(tool_name)
        clean_tools.append(
            {
                "name": tool_name,
                "description": tool.get("description") if isinstance(tool.get("description"), str) else "",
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
    if "description" in raw and not isinstance(raw.get("description"), str):
        raise ValueError("manifest.description 必须是文本。")
    if any(not isinstance(t.get("description", ""), str) for t in tools):
        raise ValueError("manifest.tools.description 必须是文本。")
    network = raw.get("network", False)
    if not isinstance(network, bool):
        raise ValueError("manifest.network 必须是布尔值。")
    if network and "network" not in permissions:
        raise ValueError("manifest.network 为 true 时 permissions 须包含 network。")
    return {
        "id": plugin_id,
        "name": name,
        "version": version,
        "description": raw.get("description") or "",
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
    """Run one declared tool of a registered + approved plugin.

    ``agent_id`` names the employee the vault credential approval is
    bound to; required iff the plugin declares ``vault_ref`` (the
    employee's actual Space must equal the plugin's Space).
    """

    tool: str = Field(..., min_length=1)
    params: Dict[str, Any] = Field(default_factory=dict)
    agent_id: Optional[str] = Field(default=None, max_length=128)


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
               if isinstance(r, dict)
               and (scope is None or _record_space(r) == scope)]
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
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_write_account_principal),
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
        if any(isinstance(r, dict) and r.get("id") == manifest["id"]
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
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """Register: re-verify hash + record tools. Still imports nothing."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        if label_or_empty(record.get("status"), 64) == "registered":
            return {"plugin": _public(record)}
        if label_or_empty(record.get("status"), 64) != "installed":
            raise _err(409, "bad_status", "插件状态不允许注册。")
        if not isinstance(record.get("install_dir"), str) \
                or not isinstance(record.get("entrypoint"), str):
            raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
        entry_path = Path(record["install_dir"]) / record["entrypoint"]
        if not entry_path.is_file():
            raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
        current_sha = _sha256_file(str(entry_path))
        if current_sha != record.get("entrypoint_sha256"):
            raise _err(409, "hash_mismatch",
                       "入口脚本与安装时记录的哈希不一致，请重新安装。")
        wanted = tool_names_or_empty(record.get("tools"))
        for other in data.get("plugins", []):
            if (not isinstance(other, dict)
                    or other.get("id") == plugin_id
                    or label_or_empty(other.get("status"), 64) != "registered"
                    or _record_space(other) != _record_space(record)):
                continue
            clash = wanted & tool_names_or_empty(other.get("tools"))
            if clash:
                raise _err(409, "tool_conflict",
                           f"工具名冲突：{sorted(clash)} 已被其他插件注册。")
        record["status"] = "registered"
        _save_registry(data)
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/approve")
def approve_external_plugin(
    plugin_id: str,
    body: ApproveRequest,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """Owner approval for first run. Network approval needs a declaration."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        if label_or_empty(record.get("status"), 64) != "registered":
            raise _err(409, "not_registered", "插件须先注册才能批准运行。")
        if body.network and not true_flag(record.get("network")):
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


def _vault_error(error: Dict[str, Any]) -> HTTPException:
    """vault_runtime 错误结果 -> HTTP（绝不含明文，口径同聊天/MCP 面）。

    awaiting_approval（含未批建单）403 带 approval_request_id，
    批准后重试同一 execute 即放行一次；在途 claim 重复提交 409
    复用同单；其余拒绝（锁定/跨 Space/不存在）403 fail-closed。
    """
    code = str(error.get("code") or "")
    status = str(error.get("status") or "")
    if code == "vault_use_claimed" or error.get("claim_in_progress"):
        http_status, out_code = 409, "vault_use_claimed"
    elif status == "awaiting_approval":
        http_status, out_code = 403, code or "vault_use_not_approved"
    else:
        http_status, out_code = 403, code or "vault_unavailable"
    detail: Dict[str, Any] = {
        "code": out_code,
        "message": str(error.get("error") or "保险库取用被拒绝，插件未执行。"),
        "status": status or "forbidden",
    }
    if error.get("approval_request_id"):
        detail["approval_request_id"] = error["approval_request_id"]
    if error.get("vault_entry_id"):
        detail["vault_entry_id"] = error["vault_entry_id"]
    return HTTPException(status_code=http_status, detail=detail)


def _claim_plugin_vault(snapshot: Dict[str, Any], body: ExecuteRequest,
                        plugin_id: str):
    """插件门全过后才 claim vault 批准（未批不执行不烧批准）。

    返回 (secret_env, secret_values, inject_names, claim_ids,
    agent_id)；无 vault_ref 声明返回空集。任一拒绝抛 HTTPException
    且零执行：缺员工身份/员工实际 Space 与插件 Space 不等在 claim
    前 fail-closed（不建永远消费不了的审批单）；未批建/复用绑
    条目+Space+员工的 credential 审批暂停；锁定/跨 Space 条目/
    在途 claim 由既有链拒绝，claim 失败已 release 不烧单。
    """
    raw_ref = snapshot.get("vault_ref")
    if not raw_ref:
        return {}, [], [], [], ""
    from src.ai.vault_runtime import (
        inject_vault_refs_claimed, parse_vault_refs,
        vault_runtime_enabled)
    from src.gateway import vault as vault_mod

    if not vault_runtime_enabled():
        raise _err(403, "vault_runtime_disabled",
                   "保险库运行时取用已关闭，声明 vault_ref 的插件"
                   "拒绝执行（不透传引用、不降级无凭证运行）。")
    try:
        refs = parse_vault_refs({"vault_ref": raw_ref})
    except ValueError as exc:
        raise _err(403, "vault_ref_invalid",
                   f"插件 vault_ref 声明非法，拒绝执行：{exc}") from exc
    lowered = [r["inject_as"].lower() for r in refs]
    if len(set(lowered)) != len(lowered):
        raise _err(403, "vault_ref_invalid",
                   "vault_ref.inject_as 大小写不敏感重复，env 注入名"
                   "会碰撞，拒绝执行。")
    agent_id = str(body.agent_id or "").strip()
    if not agent_id:
        raise _err(403, "vault_agent_required",
                   "插件声明了 vault_ref：execute 须带 agent_id 指明"
                   "批准绑定的员工，无身份拒绝执行、不建审批。")
    plugin_space = _record_space(snapshot)
    try:
        actual_space = vault_mod.agent_space_id(agent_id)
    except Exception as exc:  # noqa: BLE001 - 身份复核故障 fail-closed
        raise _err(403, "vault_unavailable",
                   "员工 Space 复核失败，拒绝执行。") from exc
    if actual_space != plugin_space:
        raise _err(403, "vault_space_moved",
                   "员工实际 Space 与插件 Space 不一致，拒绝执行、"
                   "不建审批、不消费既有批准。")
    exec_args, secrets, error, claim_ids = inject_vault_refs_claimed(
        {}, refs, agent_id=agent_id, space_id=plugin_space,
        tool_name=f"external_plugin:{plugin_id}/{body.tool}")
    if error is not None:
        raise _vault_error(error)
    secret_env = {
        f"JARVIS_VAULT_{ref['inject_as'].upper()}":
            str(exec_args[ref["inject_as"]])
        for ref in refs
    }
    return (secret_env, list(secrets),
            [ref["inject_as"] for ref in refs], list(claim_ids),
            agent_id)


@router.post("/{plugin_id}/execute")
def execute_external_plugin(
    plugin_id: str,
    body: ExecuteRequest,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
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
    if label_or_empty(snapshot.get("status"), 64) != "registered":
        raise _err(409, "not_registered", "插件尚未注册，不能执行。")
    if not parse_bool(snapshot.get("approved")):
        raise _err(403, "approval_required",
                   "首次运行须先经机主/管理员批准（fail-closed）。")
    tool_names = tool_names_or_empty(snapshot.get("tools"))
    if body.tool not in tool_names:
        raise _err(404, "tool_not_found",
                   f"插件「{plugin_id}」没有声明工具「{body.tool}」。")
    if not isinstance(snapshot.get("install_dir"), str) \
            or not isinstance(snapshot.get("entrypoint"), str):
        raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
    entry_path = Path(snapshot["install_dir"]) / snapshot["entrypoint"]
    if not entry_path.is_file():
        raise _err(409, "entrypoint_missing", "入口脚本已被删除，请重新安装。")
    current_sha = _sha256_file(str(entry_path))
    if current_sha != snapshot.get("entrypoint_sha256"):
        raise _err(409, "hash_mismatch",
                   "入口脚本与安装时记录的哈希不一致，请重新安装。")
    # Only real True on both sides grants network (sandbox-check):
    # a stored "false" declaration/approval never bool()-reads open.
    allow_network = true_flag(snapshot.get("network")) and true_flag(
        snapshot.get("approved_network")
    )
    # vault claim 在全部插件门之后：插件侧拒绝绝不烧 vault 批准；
    # finalize（锁/迁 Space 复核 + at-most-once 消费）在 spawn 前，
    # 失败 release 恢复批准、零执行；明文只进子进程 env。
    (secret_env, secret_values, inject_names,
     claim_ids, vault_agent) = _claim_plugin_vault(
        snapshot, body, plugin_id)
    if claim_ids:
        from src.ai.vault_runtime import (
            complete_vault_claims, finalize_vault_execution)

        finalize_error = finalize_vault_execution(
            claim_ids, agent_id=vault_agent,
            space_id=_record_space(snapshot))
        if finalize_error is not None:
            raise _vault_error(finalize_error)
    try:
        try:
            result = run_external_entrypoint(
                plugin_id=plugin_id,
                package_dir=snapshot["install_dir"],
                script_rel=snapshot["entrypoint"],
                params={"tool": body.tool, "params": body.params},
                allow_network=allow_network,
                requester=principal,
                secret_env=secret_env,
            )
        except ValueError as exc:
            raise _err(409, "run_refused", str(exc)) from exc
    finally:
        if claim_ids:
            complete_vault_claims(claim_ids, agent_id=vault_agent)
        secret_env.clear()
    if secret_values:
        from src.ai.vault_runtime import scrub_secrets

        result = scrub_secrets(result, secret_values)
    _audit_emit(
        "v10.external_plugin.executed", module="src.gateway.external_plugins",
        actor=principal, plugin_id=plugin_id, tool=body.tool,
        space_id=_record_space(snapshot),
        status=result["status"], outcome=(
            "success" if result["status"] == "ok" else "deny"
        ),
        vault_agent_id=vault_agent or None,
        vault_inject_as=inject_names or None,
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
        "vault_injected": inject_names,
    }


@router.delete("/{plugin_id}")
def uninstall_external_plugin(
    plugin_id: str,
    space_id: Optional[str] = Query(default=None, max_length=200),
    principal: str = Depends(require_human_principal),
    context: AccountContext = Depends(require_write_account_principal),
) -> Dict[str, Any]:
    """Uninstall: remove package dir + registry record (this Space only)."""
    with _lock:
        data = _load_registry()
        record = _find_guarded(data, plugin_id, context, space_id,
                               mutate=True)
        # Judge the whole record + target BEFORE mutating the
        # registry: garbage install_dir/space refuses 409 with the
        # registry untouched, never a half-uninstall crash or a
        # fake success while the target remains (uninstall-check).
        if uninstall_plugin_record(record) is None:
            raise _err(409, "uninstall_refused",
                       "插件登记记录不完整，本次卸载没有执行。")
        record_space = _record_space(record)
        install_dir = uninstall_dir_target(
            _plugins_root(), record.get("install_dir"))
        if install_dir is None:
            raise _err(409, "uninstall_refused",
                       "插件安装目录不合法或不存在，本次卸载没有执行。")
        data["plugins"] = [
            r for r in data.get("plugins", [])
            if not (isinstance(r, dict) and r.get("id") == plugin_id
                    and _record_space(r) == record_space)]
        _save_registry(data)
        shutil.rmtree(install_dir, ignore_errors=True)
        if install_dir.exists():
            raise _err(409, "uninstall_incomplete",
                       "插件目录未能删除，登记已移除，请手动清理残留目录。")
    _audit_emit(
        "v10.external_plugin.uninstalled", module="src.gateway.external_plugins",
        actor=principal, plugin_id=plugin_id, space_id=record_space,
    )
    return {"uninstalled": plugin_id, "space_id": record_space}


__all__ = ["router"]
