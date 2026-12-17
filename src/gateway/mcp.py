"""MCP 内部只读工具的网关入口（7-3 Step 1）。

只做一件事：让网关能经真实 MCP 协议调通进程内 MCP Server 的两个只读工具
（``memory.search`` / ``system.status``，见
``src/adapters/mcp/mcp_adapter.py: call_internal_tool``）。

规矩：

* 只有 Owner 能调（``_is_root``）；开关 ``JARVIS_MCP_ADAPTER_ENABLED``
  默认关闭，关闭时 503、不静默、不回假结果。
* 白名单之外一律 422，不接受任意工具名；外部 MCP Server 不在这里接，
  仍默认不启用。
* 每次调用写审计（``src/kernels/audit/``，与例程接口同一写法），
  按调用方账号归属（Owner 即根账号）。
"""

from __future__ import annotations

import asyncio
import logging
from importlib import metadata as _metadata
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .approvals import _is_root, _principal

logger = logging.getLogger(__name__)


def _audit(action: str, *, principal_id: str, outcome: str,
           details: Dict[str, Any], correlation_id: str) -> None:
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            principal_id or "system",
            AuditScope.L1,
            outcome,
            {"action": action, **details},
            correlation_id=correlation_id,
        )
    except Exception:  # noqa: BLE001 - 审计写不进去不能拖垮 MCP 调用
        logger.warning("mcp audit failed: %s", action)


def _package_version(name: str) -> Optional[str]:
    try:
        return str(_metadata.version(name))
    except Exception:  # noqa: BLE001 - 没装就是没装，如实报 None
        return None


class MCPCallRequest(BaseModel):
    tool: str = Field(default="", max_length=100)
    arguments: Dict[str, Any] = Field(default_factory=dict)
    # vault-mcp：arguments 带 vault_ref 时绑定的员工+Space
    # （缺省 agent 用 Owner principal；非员工身份建不了审批，
    # 未批如实 forbidden，不假装待批）。
    agent_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    # 吉祥物归属：以哪位员工身份调工具（tool_running 生产者）。
    # 必须是已存在员工，否则 422；不带则机主手动调用、不归属。
    bot_id: str = Field(default="", max_length=128)


class MCPServerUpsert(BaseModel):
    name: str = Field(default="", max_length=64)
    transport: str = Field(default="stdio", max_length=32)
    command: Optional[str] = Field(default=None, max_length=512)
    args: Any = None
    env: Optional[Dict[str, str]] = None
    url: Optional[str] = Field(default=None, max_length=2048)
    headers: Optional[Dict[str, str]] = None
    auth: Optional[str] = Field(default=None, max_length=64)
    enabled: bool = False
    timeout: Optional[float] = None


class MCPExternalCallRequest(BaseModel):
    tool: str = Field(default="", max_length=200)
    arguments: Dict[str, Any] = Field(default_factory=dict)
    # S3-3 的 confirm 落点已被 S3-4 正式审批流取代：confirm 不再能放行
    # 写类调用（保留字段只为兼容旧客户端，置 true 也只会建待批单）。
    confirm: bool = False
    approval_id: Optional[str] = Field(default=None, max_length=128)
    agent_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    # 吉祥物归属（同 MCPCallRequest.bot_id）：写类待批时写进审批
    # run inputs，员工进 awaiting_approval，决定后解除再执行。
    bot_id: str = Field(default="", max_length=128)


def build_router(viewer_dependency: Optional[Callable[..., Any]] = None) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    router = APIRouter(prefix="/v1/mcp", tags=["mcp"])

    def _require_root(viewer: Any) -> str:
        if not _is_root(viewer):
            raise HTTPException(
                status_code=403,
                detail={"code": "not_owner", "message": "只有 Owner 能调 MCP 内部工具"},
            )
        return _principal(viewer)

    def _vault_pause(payload: Dict[str, Any]) -> HTTPException:
        """vault 未放行映射：待批 202 / 拒绝 403，payload 无明文。"""
        status = payload.get("status")
        detail = {
            "code": payload.get("code") or (
                "vault_use_pending_approval"
                if status == "awaiting_approval" else "vault_forbidden"),
            "message": payload.get("error") or "保险库取用未放行",
            "status": status,
            "approval_request_id": payload.get("approval_request_id"),
            "vault_entry_id": payload.get("vault_entry_id"),
        }
        return HTTPException(
            status_code=202 if status == "awaiting_approval" else 403,
            detail=detail)
    def _avatar_bot(bot_id: str) -> str:
        """校验吉祥物归属：声称的 bot_id 必须是已存在员工。"""
        clean = str(bot_id or "").strip()
        if not clean:
            return ""
        from src.avatar_state_adapters import resolve_known_bot_id

        resolved = resolve_known_bot_id(clean)
        if not resolved:
            raise HTTPException(status_code=422, detail={
                "code": "unknown_bot",
                "message": f"没有这位员工：{clean}，不能把工具调用记到他头上。"})
        return resolved

    def _tool_started(bot_id: str, tool: str) -> None:
        if bot_id:
            from src.avatar_state_adapters import notify_tool_started

            notify_tool_started(bot_id, tool)

    def _tool_finished(bot_id: str, tool: str, success: bool) -> None:
        if bot_id:
            from src.avatar_state_adapters import notify_tool_finished

            notify_tool_finished(bot_id, tool, success=success)

    @router.get("/status")
    def mcp_status(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """MCP 接线状态：开关、版本口径、可调的内部工具。"""
        owner = _require_root(viewer)
        from src.adapters.mcp.mcp_adapter import (
            MCP_INTERNAL_TOOLS,
            MCP_WIRING_STATUS,
            is_adapter_enabled,
        )

        return {
            "enabled": is_adapter_enabled(),
            "wiring_status": MCP_WIRING_STATUS,
            "internal_tools": list(MCP_INTERNAL_TOOLS),
            "versions": {
                "mcp": _package_version("mcp"),
                "fastmcp_slim": _package_version("fastmcp-slim"),
            },
            "owner": owner,
        }

    @router.post("/call")
    async def mcp_call(
        payload: MCPCallRequest, viewer: Any = Depends(dependency)
    ) -> Dict[str, Any]:
        """经真实 MCP 协议调一次内部只读工具。"""
        owner = _require_root(viewer)
        tool = (payload.tool or "").strip()
        if not tool:
            raise HTTPException(
                status_code=422,
                detail={"code": "empty_tool", "message": "要调的工具名不能为空"},
            )
        from src.adapters.mcp.mcp_adapter import (
            MCP_INTERNAL_TOOLS,
            MCPDisabledError,
            MCPToolError,
            MCPVaultError,
            call_internal_tool,
            is_adapter_enabled,
        )

        bot_id = _avatar_bot(payload.bot_id)
        # 工具真分发前才进 tool_running：开关关/白名单外根本没执行，
        # 不发 started（否则员工会被假 error 锁定）。
        dispatched = bool(bot_id) and is_adapter_enabled() \
            and tool in MCP_INTERNAL_TOOLS
        if dispatched:
            _tool_started(bot_id, tool)
        try:
            result = await call_internal_tool(
                tool, payload.arguments, owner, timeout=30.0,
                agent_id=payload.agent_id or owner,
                space_id=payload.space_id,
            )
        except MCPVaultError as exc:
            _audit(
                "mcp.call_vault_paused", principal_id=owner,
                outcome="pending"
                if exc.payload.get("status") == "awaiting_approval"
                else "deny",
                details={"tool": tool,
                         "status": exc.payload.get("status"),
                         "approval_request_id":
                             exc.payload.get("approval_request_id"),
                         "vault_entry_id":
                             exc.payload.get("vault_entry_id")},
                correlation_id="",
            )
            raise _vault_pause(exc.payload) from exc
        except MCPDisabledError as exc:
            _audit(
                "mcp.call_disabled", principal_id=owner, outcome="deny",
                details={"tool": tool, "reason": str(exc)}, correlation_id="",
            )
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "mcp_disabled",
                    "message": "MCP 未启用（JARVIS_MCP_ADAPTER_ENABLED 默认关闭）。"
                    "打开开关后才能调内部只读工具。",
                },
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={"code": "bad_tool", "message": str(exc)},
            ) from exc
        except MCPToolError as exc:
            if dispatched:
                _tool_finished(bot_id, tool, False)
            _audit(
                "mcp.call_failed", principal_id=owner, outcome="deny",
                details={"tool": tool, "error": str(exc)}, correlation_id="",
            )
            raise HTTPException(
                status_code=502,
                detail={"code": "mcp_tool_error", "message": str(exc)},
            ) from exc
        except asyncio.TimeoutError as exc:
            if dispatched:
                _tool_finished(bot_id, tool, False)
            _audit(
                "mcp.call_timeout", principal_id=owner, outcome="deny",
                details={"tool": tool, "timeout_seconds": 30}, correlation_id="",
            )
            raise HTTPException(
                status_code=504,
                detail={"code": "mcp_timeout", "message": "内部 MCP 工具调用超时（30 秒）"},
            ) from exc
        except Exception as exc:  # noqa: BLE001 - 协议层异常也要收尾状态
            # 如 system.status 无 status_fn 未注册时 FastMCP 抛
            # ToolError：工具没跑成，如实 502 并发 tool.error，
            # 不能让员工卡在 tool_running。
            if dispatched:
                _tool_finished(bot_id, tool, False)
            _audit(
                "mcp.call_failed", principal_id=owner, outcome="deny",
                details={"tool": tool, "error": str(exc)},
                correlation_id="",
            )
            raise HTTPException(
                status_code=502,
                detail={"code": "mcp_tool_error", "message": str(exc)},
            ) from exc
        if dispatched:
            _tool_finished(bot_id, tool, True)
        _audit(
            "mcp.call", principal_id=owner, outcome="success",
            details={"tool": tool}, correlation_id="",
        )
        return {"tool": tool, "result": result}

    # ------------------------------------------------ S3-3：server 管理面
    # 增/删/查/启停 + 发现 + 外部调用。全部 Owner-only；配置写
    # configs/mcp/servers.json（JARVIS_MCP_CONFIG_PATH 可覆盖），原子写；
    # 每次增删/启停/发现/调用都记审计。坏配置给人话（422），不给堆栈。

    def _store():
        from src.mcp_client import store

        return store

    def _cfg_error(exc: Exception) -> HTTPException:
        return HTTPException(
            status_code=422, detail={"code": "bad_mcp_config", "message": str(exc)}
        )

    @router.get("/servers")
    def mcp_servers_list(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        try:
            servers = store.load_servers()
        except Exception as exc:  # noqa: BLE001 - 人话报错
            raise _cfg_error(exc) from exc
        discovered = store.load_discovered()
        out = []
        for s in servers:
            entry = dict(s)
            entry["discovered_tools"] = [
                t.get("name") for t in (discovered.get(s["name"]) or {}).get("tools", [])
            ]
            out.append(entry)
        return {"servers": out, "count": len(out), "owner": owner}

    @router.post("/servers")
    def mcp_server_create(payload: MCPServerUpsert, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        raw = payload.model_dump(exclude_none=True)
        try:
            entry = store.add_server(raw)
        except Exception as exc:  # noqa: BLE001
            raise _cfg_error(exc) from exc
        _audit("mcp.server.create", principal_id=owner, outcome="success",
               details={"server": entry["name"], "transport": entry["transport"],
                        "enabled": entry["enabled"]}, correlation_id="")
        return {"server": entry}

    @router.get("/servers/{name}")
    def mcp_server_get(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        store = _store()
        entry = store.get_server(name)
        if entry is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        discovered = store.load_discovered().get(name) or {}
        return {"server": entry, "discovered": discovered}

    @router.delete("/servers/{name}")
    def mcp_server_delete(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        if not store.remove_server(name):
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server，删不了。"})
        store.drop_discovered(name)
        _audit("mcp.server.delete", principal_id=owner, outcome="success",
               details={"server": name}, correlation_id="")
        return {"deleted": name}

    @router.post("/servers/{name}/enable")
    def mcp_server_enable(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        try:
            entry = store.set_enabled(name, True)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server", "message": str(exc)}) from exc
        _audit("mcp.server.enable", principal_id=owner, outcome="success",
               details={"server": name}, correlation_id="")
        return {"server": entry}

    @router.post("/servers/{name}/disable")
    def mcp_server_disable(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        try:
            entry = store.set_enabled(name, False)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server", "message": str(exc)}) from exc
        _audit("mcp.server.disable", principal_id=owner, outcome="success",
               details={"server": name}, correlation_id="")
        return {"server": entry}

    @router.post("/servers/{name}/discover")
    async def mcp_server_discover(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """连接 server 跑 tools/list，按 V7 技能包清单登记并缓存发现结果。"""
        owner = _require_root(viewer)
        store = _store()
        cfg = store.get_server(name)
        if cfg is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        if not cfg.get("enabled"):
            raise HTTPException(status_code=409, detail={
                "code": "server_disabled",
                "message": f"MCP server「{name}」还没启用，先启用再做工具发现。"})
        from src.mcp_client.bridge import build_skill_manifest, discover_server

        try:
            tools = await discover_server(cfg)
        except Exception as exc:  # noqa: BLE001 - 连接失败给人话
            _audit("mcp.server.discover_failed", principal_id=owner, outcome="deny",
                   details={"server": name, "error": str(exc)}, correlation_id="")
            raise HTTPException(status_code=502, detail={
                "code": "mcp_discover_failed", "message": str(exc)}) from exc
        manifest = build_skill_manifest(name, cfg, tools)
        store.save_discovered(name, tools, manifest)
        _audit("mcp.server.discover", principal_id=owner, outcome="success",
               details={"server": name, "tools": [t["name"] for t in tools]},
               correlation_id="")
        return {"server": name, "tools": tools, "manifest": manifest}

    @router.get("/servers/{name}/manifest")
    def mcp_server_manifest(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        store = _store()
        discovered = store.load_discovered().get(name) or {}
        if not discovered.get("manifest"):
            raise HTTPException(status_code=404, detail={
                "code": "not_discovered",
                "message": f"MCP server「{name}」还没有发现过工具，先调 discover。"})
        return {"manifest": discovered["manifest"]}

    @router.post("/servers/{name}/call")
    async def mcp_server_call(name: str, payload: MCPExternalCallRequest,
                              viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """调一个已发现的外部工具。写类走 S3-4 正式审批流：先建待批
        记录（202 + approval_id），机主在审批中心批准后带 approval_id
        回调才执行一次；confirm 字段已不再能放行写类调用。"""
        owner = _require_root(viewer)
        store = _store()
        cfg = store.get_server(name)
        if cfg is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        if not cfg.get("enabled"):
            raise HTTPException(status_code=409, detail={
                "code": "server_disabled",
                "message": f"MCP server「{name}」处于停用状态，不能调用。"})
        tool_name = (payload.tool or "").strip()
        discovered = (store.load_discovered().get(name) or {}).get("tools", [])
        known = {t.get("name"): t for t in discovered}
        if tool_name not in known:
            raise HTTPException(status_code=422, detail={
                "code": "unknown_external_tool",
                "message": f"工具「{tool_name}」不在 server「{name}」的发现清单里，"
                           "先 discover 再调用。"})
        from src.mcp_client.bridge import classify_tool

        bot_id = _avatar_bot(payload.bot_id)
        kind = classify_tool(known[tool_name])
        if kind == "write":
            # S3-4 正式审批流：写类调用先建待批记录（审批中心同一条），
            # 机主批准后带 approval_id 回来才执行，且只执行一次。
            from src.mcp_client import approval_flow

            if not payload.approval_id:
                record = approval_flow.request_write_call(
                    server=name, tool=tool_name, arguments=payload.arguments,
                    submitted_by=owner, owner_account_id=owner,
                    bot_id=bot_id)
                if bot_id:
                    # 建单即真等待：员工进 awaiting_approval；决定时
                    # workflow.approval.decided 按 inputs.bot_id 解除。
                    from .a2b import emit_approval_event

                    emit_approval_event(
                        record["approval_id"], f"mcp.write:{name}.{tool_name}",
                        "pending", bot_id=bot_id)
                _audit("mcp.external_call_pending_approval", principal_id=owner,
                       outcome="pending",
                       details={"server": name, "tool": tool_name,
                                "approval_id": record["approval_id"]},
                       correlation_id="")
                raise HTTPException(status_code=202, detail={
                    "code": "write_tool_pending_approval",
                    "message": f"工具「{tool_name}」是写类工具，已生成待批记录 "
                               f"{record['approval_id']}，机主批准后带 approval_id 再调一次才执行。",
                    "approval_id": record["approval_id"]})
            status = approval_flow.write_call_status(payload.approval_id)
            if status is None:
                raise HTTPException(status_code=404, detail={
                    "code": "approval_not_found",
                    "message": f"查无此审批单：{payload.approval_id}"})
            if status["server"] != name or status["tool"] != tool_name:
                raise HTTPException(status_code=409, detail={
                    "code": "approval_mismatch",
                    "message": "该审批单批的不是这次调用（server/工具不一致），不能挪用。"})
            if status["status"] != "approved":
                raise HTTPException(status_code=409, detail={
                    "code": "write_tool_not_approved",
                    "message": f"审批单当前状态是 {status['status']}，未获批准前不会执行。"})
            if status["executed"]:
                raise HTTPException(status_code=409, detail={
                    "code": "write_tool_already_executed",
                    "message": "该审批单已执行过一次，不会重复执行。"})

            # vault-mcp：claim 前先预检保险库批准（不消费）——未批
            # 先建 vault 审批暂停，写类 claim 不烧；批准后带同一
            # approval_id 回调，执行时 adapter 面一次性消费注入。
            # 预检对象是审批单已存 arguments（执行真值），非回调体。
            from src.ai.vault_runtime import preflight_vault_execution

            vault_pause = preflight_vault_execution(
                status.get("arguments") or {},
                agent_id=payload.agent_id or owner,
                space_id=payload.space_id, tool_name=tool_name)
            if vault_pause is not None:
                _audit("mcp.external_call_vault_paused",
                       principal_id=owner,
                       outcome="pending"
                       if vault_pause.get("status") == "awaiting_approval"
                       else "deny",
                       details={"server": name, "tool": tool_name,
                                "approval_id": payload.approval_id,
                                "vault_approval_request_id":
                                    vault_pause.get(
                                        "approval_request_id")},
                       correlation_id="")
                raise _vault_pause(vault_pause)

            def _exec(server_: str, tool_: str, arguments_: Dict[str, Any]) -> str:
                from src.mcp_client.bridge import call_external_tool_sync

                return call_external_tool_sync(
                    cfg, tool_, arguments_,
                    agent_id=payload.agent_id or owner,
                    space_id=payload.space_id)

            from src.adapters.mcp.mcp_adapter import MCPVaultError

            exec_bot = str(status.get("bot_id") or "") or bot_id
            if exec_bot:
                from .a2b import emit_approval_event

                emit_approval_event(
                    payload.approval_id, f"mcp.write:{name}.{tool_name}",
                    "approved", bot_id=exec_bot)
            _tool_started(exec_bot, tool_name)
            try:
                outcome = approval_flow.execute_write_call(
                    payload.approval_id, executor=_exec, actor=owner)
            except MCPVaultError as exc:
                _tool_finished(exec_bot, tool_name, False)
                raise _vault_pause(exc.payload) from exc
            except Exception:
                _tool_finished(exec_bot, tool_name, False)
                raise
            _tool_finished(exec_bot, tool_name,
                           bool(outcome.get("executed")))
            if not outcome.get("executed"):
                raise HTTPException(status_code=409, detail={
                    "code": "write_tool_not_executed",
                    "message": f"写类调用未执行：{outcome.get('reason', 'unknown')}"})
            _audit("mcp.external_call", principal_id=owner, outcome="success",
                   details={"server": name, "tool": tool_name, "kind": kind,
                            "approval_id": payload.approval_id}, correlation_id="")
            return {"server": name, "tool": tool_name, "kind": kind,
                    "source": f"mcp:{name}", "approval_id": payload.approval_id,
                    "result": outcome["result"]}
        from src.adapters.mcp.mcp_adapter import MCPAdapter, MCPServerConfig

        adapter = MCPAdapter()
        adapter.servers[name] = MCPServerConfig(
            name=name, command=cfg.get("command", "") or "",
            args=list(cfg.get("args") or []), env=cfg.get("env"), enabled=True,
            transport=cfg.get("transport", "stdio") or "stdio", url=cfg.get("url"),
            headers=cfg.get("headers"), auth=cfg.get("auth"),
            timeout=float(cfg.get("timeout", 30.0)))
        from src.adapters.mcp.mcp_adapter import MCPVaultError

        _tool_started(bot_id, tool_name)
        try:
            result = await adapter.call_tool(
                name, tool_name, payload.arguments,
                agent_id=payload.agent_id or owner,
                space_id=payload.space_id)
        except MCPVaultError as exc:
            _audit("mcp.external_call_vault_paused", principal_id=owner,
                   outcome="pending"
                   if exc.payload.get("status") == "awaiting_approval"
                   else "deny",
                   details={"server": name, "tool": tool_name,
                            "vault_approval_request_id":
                                exc.payload.get("approval_request_id")},
                   correlation_id="")
            raise _vault_pause(exc.payload) from exc
        except Exception as exc:  # noqa: BLE001
            _tool_finished(bot_id, tool_name, False)
            _audit("mcp.external_call_failed", principal_id=owner, outcome="deny",
                   details={"server": name, "tool": tool_name, "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=502, detail={
                "code": "mcp_external_call_failed", "message": str(exc)}) from exc
        finally:
            await adapter.disconnect_all()
        _tool_finished(bot_id, tool_name, True)
        texts = [getattr(c, "text", "") for c in (result.content or [])]
        _audit("mcp.external_call", principal_id=owner, outcome="success",
               details={"server": name, "tool": tool_name, "kind": kind},
               correlation_id="")
        return {"server": name, "tool": tool_name, "kind": kind,
                "source": f"mcp:{name}",
                "result": "\n".join(t for t in texts if t)}

    return router
