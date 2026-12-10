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

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from src.ai.audit import emit as _audit_emit
from .external_plugin_sandbox import run_external_entrypoint
from .policy import require_admin_principal, require_human_principal
from .skill_runtime import _sha256_file, data_root

router = APIRouter(prefix="/v1/external-plugins", tags=["external-plugins"])

ALLOWED_PERMISSIONS = ("read_own_files", "write_run_dir", "network")
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_TOOL_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")

_lock = threading.Lock()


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


def _find(data: Dict[str, Any], plugin_id: str) -> Optional[Dict[str, Any]]:
    for record in data.get("plugins", []):
        if str(record.get("id") or "") == plugin_id:
            return record
    return None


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
    }


def _err(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status, detail={"code": code, "message": message}
    )


def _validate_manifest(raw: Any) -> Dict[str, Any]:
    """Strict manifest validation; anything unknown fails install."""
    if not isinstance(raw, dict):
        raise ValueError("manifest.json 必须是 JSON 对象。")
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
    }


def _check_no_symlinks(source: Path) -> None:
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"插件包内不允许符号链接：{path.name}。")


class InstallRequest(BaseModel):
    """Install from a local package directory (no URL download)."""

    source_dir: str = Field(..., min_length=1, description="本机插件包目录绝对路径")


class ApproveRequest(BaseModel):
    """Owner approval for first run; network is a separate flag."""

    network: bool = Field(default=False, description="是否同时批准联网")


class ExecuteRequest(BaseModel):
    """Run one declared tool of a registered + approved plugin."""

    tool: str = Field(..., min_length=1)
    params: Dict[str, Any] = Field(default_factory=dict)


@router.get("")
def list_external_plugins(
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    """List installed external plugins with their real lifecycle state."""
    with _lock:
        data = _load_registry()
    plugins = [_public(r) for r in data.get("plugins", [])]
    return {"total": len(plugins), "plugins": plugins}


@router.get("/{plugin_id}")
def get_external_plugin(
    plugin_id: str,
    principal: str = Depends(require_human_principal),
) -> Dict[str, Any]:
    with _lock:
        record = _find(_load_registry(), plugin_id)
    if record is None:
        raise _err(404, "plugin_not_found", f"没有找到外部插件「{plugin_id}」。")
    return {"plugin": _public(record)}


@router.post("", status_code=201)
def install_external_plugin(
    body: InstallRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Install: validate + copy + hash. Imports nothing."""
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
    with _lock:
        data = _load_registry()
        if _find(data, manifest["id"]) is not None:
            raise _err(409, "plugin_exists",
                       f"插件「{manifest['id']}」已安装，先卸载再重装。")
        dest = _plugins_root() / manifest["id"]
        if dest.exists():
            raise _err(409, "plugin_exists",
                       f"插件目录「{manifest['id']}」已存在，先卸载再重装。")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, dest, symlinks=False)
        record = {
            **manifest,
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
    )
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/register")
def register_external_plugin(
    plugin_id: str,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Register: re-verify hash + record tools. Still imports nothing."""
    with _lock:
        data = _load_registry()
        record = _find(data, plugin_id)
        if record is None:
            raise _err(404, "plugin_not_found", f"没有找到外部插件「{plugin_id}」。")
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
            if other["id"] == plugin_id or other.get("status") != "registered":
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
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Owner approval for first run. Network approval needs a declaration."""
    with _lock:
        data = _load_registry()
        record = _find(data, plugin_id)
        if record is None:
            raise _err(404, "plugin_not_found", f"没有找到外部插件「{plugin_id}」。")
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
    )
    return {"plugin": _public(record)}


@router.post("/{plugin_id}/execute")
def execute_external_plugin(
    plugin_id: str,
    body: ExecuteRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Execute one declared tool, sandboxed. Unapproved/unregistered refuse."""
    with _lock:
        data = _load_registry()
        record = _find(data, plugin_id)
        if record is None:
            raise _err(404, "plugin_not_found", f"没有找到外部插件「{plugin_id}」。")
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
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """Uninstall: remove package dir + registry record."""
    with _lock:
        data = _load_registry()
        record = _find(data, plugin_id)
        if record is None:
            raise _err(404, "plugin_not_found", f"没有找到外部插件「{plugin_id}」。")
        data["plugins"] = [r for r in data.get("plugins", []) if r["id"] != plugin_id]
        _save_registry(data)
        install_dir = Path(record["install_dir"])
        if install_dir.exists() and install_dir.parent == _plugins_root():
            shutil.rmtree(install_dir, ignore_errors=True)
    _audit_emit(
        "v10.external_plugin.uninstalled", module="src.gateway.external_plugins",
        actor=principal, plugin_id=plugin_id,
    )
    return {"uninstalled": plugin_id}


__all__ = ["router"]
