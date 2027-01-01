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
from pydantic import BaseModel, Field, StrictBool

from .approvals import require_root_principal
from src.kernels.audit.state_change import make_state_auditor

logger = logging.getLogger(__name__)


_audit = make_state_auditor(logger, "mcp")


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
    # 授权绑定（优先7）：绑 Space + 可见员工名单；缺省未绑定=机主专用。
    space_id: str = Field(default="", max_length=200)
    visible_bots: Any = None


class MCPExternalCallRequest(BaseModel):
    tool: str = Field(default="", max_length=200)
    arguments: Dict[str, Any] = Field(default_factory=dict)
    # S3-3 的 confirm 落点已被 S3-4 正式审批流取代：confirm 不再能放行
    # 写类调用（保留字段只为兼容旧客户端，置 true 也只会建待批单）。
    confirm: StrictBool = False
    approval_id: Optional[str] = Field(default=None, max_length=128)
    agent_id: Optional[str] = Field(default=None, max_length=128)
    space_id: Optional[str] = Field(default=None, max_length=128)
    # 吉祥物归属（同 MCPCallRequest.bot_id）：写类待批时写进审批
    # run inputs，员工进 awaiting_approval，决定后解除再执行。
    bot_id: str = Field(default="", max_length=128)


def build_router(
    viewer_dependency: Optional[Callable[..., Any]] = None,
    write_dependency: Optional[Callable[..., Any]] = None,
) -> APIRouter:
    from .approvals import _no_viewer

    dependency = viewer_dependency or _no_viewer
    write_dependency = write_dependency or dependency
    router = APIRouter(prefix="/v1/mcp", tags=["mcp"])

    def _require_root(viewer: Any) -> str:
        return require_root_principal(viewer, "只有 Owner 能调 MCP 内部工具")

    def _vault_pause(payload: Dict[str, Any],
                     write_approval_id: str = "") -> HTTPException:
        """vault 未放行映射：待批 202 / 拒绝 403，payload 无明文。

        写类两单暂停时两张单号都回：``approval_id`` /
        ``write_approval_id`` 是写单（恢复执行凭它），
        ``vault_approval_request_id`` 是保险库单；
        ``approval_request_id`` 保留旧口径（保险库单号）。
        """
        status = payload.get("status")
        detail = {
            "code": payload.get("code") or (
                "vault_use_pending_approval"
                if status == "awaiting_approval" else "vault_forbidden"),
            "message": payload.get("error") or "保险库取用未放行",
            "status": status,
            "approval_request_id": payload.get("approval_request_id"),
            "vault_approval_request_id":
                payload.get("approval_request_id"),
            "vault_entry_id": payload.get("vault_entry_id"),
        }
        if write_approval_id:
            detail["approval_id"] = write_approval_id
            detail["write_approval_id"] = write_approval_id
            detail["write_status"] = "approved"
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

    # store 读隔离（I/J v35）：async 端点此前在 loop 内同步
    # get_server/load_discovered（64MB 上限文件读+JSON 解析，
    # 慢读探针心跳停摆 1.22s）+ save_discovered 同步写锁。
    # 改走 bridge 有界线程池（v33/v34 同池同口径）：满员/
    # 超时 503 retryable 且未碰外部 server、未建审批单、
    # 未消费 claim；坏配置 422 人话（与同步管理面同口径，
    # 此前 async 面裸抛 500）。_exec 内的 _authorize 在执行
    # 线程内同步复核不在 loop 上，保持不变。
    async def _store_call(owner: str, action: str, coro: Any) -> Any:
        from src.mcp_client.bridge import MCPServerBusyError
        from src.mcp_client.store import MCPConfigError

        try:
            return await coro
        except MCPServerBusyError as exc:
            _audit("mcp.store_busy", principal_id=owner,
                   outcome="deny",
                   details={"action": action, "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_store_busy", "retryable": True,
                "message": str(exc)}) from exc
        except TimeoutError as exc:
            _audit("mcp.store_busy", principal_id=owner,
                   outcome="deny",
                   details={"action": action,
                            "error": "store 读取超时"},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_store_busy", "retryable": True,
                "message": "MCP 配置读取超时，稍后再试。"}) from exc
        except MCPConfigError as exc:
            raise _cfg_error(exc) from exc

    async def _get_server_async(name: str, owner: str) -> Any:
        from src.mcp_client.bridge import get_server_async

        return await _store_call(
            owner, "get_server", get_server_async(name))

    async def _load_discovered_async(owner: str) -> Any:
        from src.mcp_client.bridge import load_discovered_async

        return await _store_call(
            owner, "load_discovered", load_discovered_async())

    async def _save_discovered_async(
            name: str, tools: Any, manifest: Any, owner: str) -> Any:
        from src.mcp_client.bridge import save_discovered_async

        return await _store_call(
            owner, "save_discovered",
            save_discovered_async(name, tools, manifest))

    # 写路径隔离（I/J v36）：async 写端点此前在 loop 内同步
    # 建单/查状态/执行（执行含同步工具调用最长等满配置
    # timeout，探针慢执行 1.2s 心跳停摆 1.249s）+ 保险库
    # 预检/agent_space 同步 DB 读。改走 bridge 有界池：
    # 满员/DB 时限超时 503 retryable mcp_write_busy（建单
    # 重试复用同一单、执行满员在 claim 前拒绝不烧单）；
    # 执行无时限等真结束，其 TimeoutError 是工具自身异常
    # 不折成 busy（map_timeout=False）。
    async def _write_call(owner: str, action: str, coro: Any,
                          *, map_timeout: bool = True) -> Any:
        from src.mcp_client.approval_flow import MCPWritePendingBusyError
        from src.mcp_client.bridge import MCPServerBusyError

        try:
            return await coro
        except MCPWritePendingBusyError as exc:
            _audit("mcp.write_pending_busy", principal_id=owner,
                   outcome="deny",
                   details={"action": action, "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_write_pending_busy", "retryable": True,
                "message": f"{exc}；未建新单，可稍后重试。"}) \
                from exc
        except MCPServerBusyError as exc:
            _audit("mcp.write_busy", principal_id=owner,
                   outcome="deny",
                   details={"action": action, "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_write_busy", "retryable": True,
                "message": f"{exc}；审批单未消费，可稍后重试。"}) \
                from exc
        except TimeoutError as exc:
            if not map_timeout:
                raise
            _audit("mcp.write_busy", principal_id=owner,
                   outcome="deny",
                   details={"action": action,
                            "error": "写路径 DB 超时"},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_write_busy", "retryable": True,
                "message": "写审批处理超时，稍后重试同一请求"
                           "（建单会复用同一单，不会重复执行）。"}) \
                from exc

    async def _blocking_write(owner: str, action: str,
                              fn: Callable[[], Any]) -> Any:
        from src.mcp_client.bridge import run_blocking_async

        return await _write_call(owner, action, run_blocking_async(
            fn, timeout_s=10.0, busy_label=action,
            timeout_label=action))

    def _invalidate() -> None:
        # 撤销即失效：增删/启停/发现后清工具缓存，下一轮重建工具面；
        # 执行闸另有新鲜复核，缓存失效只是提示面同步。
        try:
            from src.ai.jarvis import invalidate_tool_cache

            invalidate_tool_cache()
        except Exception:  # noqa: BLE001 - 缓存失效失败不阻断管理面
            pass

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
            entry = store.redact_server(s)
            entry["discovered_tools"] = [
                t.get("name") for t in (discovered.get(s["name"]) or {}).get("tools", [])
            ]
            out.append(entry)
        return {"servers": out, "count": len(out), "owner": owner}

    # 预置服务目录（常用服务 6 卡，分片C）：目录真源在
    # src/mcp_client/presets.py，前端只消费本通道；添加落既有
    # store 注册面（默认停用），启停/发现走下方既有端点。
    @router.get("/presets")
    def mcp_presets_list(viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        _require_root(viewer)
        from src.mcp_client import presets

        try:
            items = presets.list_presets()
        except Exception as exc:  # noqa: BLE001 - 人话报错
            raise _cfg_error(exc) from exc
        return {"presets": items, "count": len(items)}

    @router.post("/presets/{preset_id}/install")
    def mcp_preset_install(preset_id: str,
                           viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        from src.common.preset_value import (
            preset_id_for_message,
            preset_id_or_none,
        )
        from src.mcp_client import presets

        # preset-check: one judged id for lookup/message/audit/
        # refill; a padded or 100k-char path id never echoes raw.
        judged_id = preset_id_or_none(preset_id)
        if judged_id is None or presets.get_preset(judged_id) is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_preset",
                "message": f"没有叫「{preset_id_for_message(preset_id)}」"
                           "的预置服务，无法添加。"})
        store = _store()
        try:
            entry = presets.install_preset(judged_id)
        except Exception as exc:  # noqa: BLE001 - 重名等给人话 409
            raise HTTPException(status_code=409, detail={
                "code": "preset_install_conflict",
                "message": str(exc)}) from exc
        _audit("mcp.preset.install", principal_id=owner, outcome="success",
               details={"preset": judged_id, "server": entry["name"],
                        "enabled": entry["enabled"]}, correlation_id="")
        _invalidate()
        item = next((x for x in presets.list_presets()
                     if x["id"] == judged_id), None)
        return {"preset": item, "server": store.redact_server(entry)}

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
        _invalidate()
        return {"server": store.redact_server(entry)}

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
        return {"server": store.redact_server(entry), "discovered": discovered}

    @router.patch("/servers/{name}")
    def mcp_server_patch(name: str, payload: MCPServerUpsert,
                         viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """改绑/改配置：space_id、visible_bots（分配/撤销员工）、
        env/headers（脱敏占位符回传=保留旧值）等。撤销分配后
        执行闸新鲜复核，下一次调用即拒。"""
        owner = _require_root(viewer)
        store = _store()
        if store.get_server(name) is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        raw = payload.model_dump(exclude_none=True, exclude_unset=True)
        raw.pop("name", None)
        try:
            entry = store.update_server(name, raw)
        except Exception as exc:  # noqa: BLE001 - 人话报错
            raise _cfg_error(exc) from exc
        _invalidate()
        _audit("mcp.server.patch", principal_id=owner, outcome="success",
               details={"server": name,
                        "space_id": entry.get("space_id", ""),
                        "visible_bots": entry.get("visible_bots", [])},
               correlation_id="")
        return {"server": store.redact_server(entry)}

    @router.delete("/servers/{name}")
    def mcp_server_delete(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        owner = _require_root(viewer)
        store = _store()
        if not store.remove_server(name):
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server，删不了。"})
        store.drop_discovered(name)
        _invalidate()
        _audit("mcp.server.delete", principal_id=owner, outcome="success",
               details={"server": name}, correlation_id="")
        return {"deleted": name}

    def _set_server_enabled(name: str, viewer: Any, enabled: bool) -> Dict[str, Any]:
        """MCP server 启停唯一判定（backend-five24）。"""
        owner = _require_root(viewer)
        store = _store()
        try:
            entry = store.set_enabled(name, enabled)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server", "message": str(exc)}) from exc
        _audit("mcp.server.enable" if enabled else "mcp.server.disable",
               principal_id=owner, outcome="success",
               details={"server": name}, correlation_id="")
        _invalidate()
        return {"server": store.redact_server(entry)}

    @router.post("/servers/{name}/enable")
    def mcp_server_enable(name: str, viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        return _set_server_enabled(name, viewer, True)

    @router.post("/servers/{name}/disable")
    def mcp_server_disable(name: str, viewer: Any = Depends(write_dependency)) -> Dict[str, Any]:
        return _set_server_enabled(name, viewer, False)

    @router.post("/servers/{name}/discover")
    async def mcp_server_discover(name: str, viewer: Any = Depends(dependency)) -> Dict[str, Any]:
        """连接 server 跑 tools/list，按 V7 技能包清单登记并缓存发现结果。"""
        owner = _require_root(viewer)
        store = _store()
        cfg = await _get_server_async(name, owner)
        if cfg is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        if not store.server_enabled(cfg):
            raise HTTPException(status_code=409, detail={
                "code": "server_disabled",
                "message": f"MCP server「{name}」还没启用，先启用再做工具发现。"})
        from src.mcp_client.bridge import MCPServerBusyError, build_skill_manifest, discover_server

        try:
            tools = await discover_server(cfg)
        except MCPServerBusyError as exc:
            # 发现在途满员（I/J v32）：确定未连外部 server，
            # 503 retryable 与写调用 busy 同口径，不折成 502
            # 连接失败误导重试风暴。
            _audit("mcp.server.discover_busy", principal_id=owner,
                   outcome="deny",
                   details={"server": name, "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_discover_busy", "retryable": True,
                "message": str(exc)}) from exc
        except Exception as exc:  # noqa: BLE001 - 连接失败给人话
            _audit("mcp.server.discover_failed", principal_id=owner, outcome="deny",
                   details={"server": name, "error": str(exc)}, correlation_id="")
            raise HTTPException(status_code=502, detail={
                "code": "mcp_discover_failed", "message": str(exc)}) from exc
        manifest = build_skill_manifest(name, cfg, tools)
        await _save_discovered_async(name, tools, manifest, owner)
        _invalidate()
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
        """调一个已发现的外部工具。写类走 S3-4 正式审批流：提交建
        待批记录（202 + approval_id），机主批准后带 approval_id 回调
        才执行一次；confirm 字段已不再能放行写类调用。带 vault_ref
        时提交即建保险库单、写单绑定员工+Space，两单任意顺序批准，
        暂停响应双单号、恢复只凭写单号（vault-write-order）。"""
        owner = _require_root(viewer)
        store = _store()
        cfg = await _get_server_async(name, owner)
        if cfg is None:
            raise HTTPException(status_code=404, detail={
                "code": "no_such_server",
                "message": f"没有叫「{name}」的 MCP server。"})
        if not store.server_enabled(cfg):
            raise HTTPException(status_code=409, detail={
                "code": "server_disabled",
                "message": f"MCP server「{name}」处于停用状态，不能调用。"})
        # 校验顺序调和（stopbleed vs mascot_producers2 两契约并存）：
        # server 绑了 Space 时分配门先行——未分配（含未知员工）先
        # 403 mcp_not_allocated，不向未授权者泄露员工是否存在；
        # 未绑 Space 时未知员工先 422 unknown_bot，再查分配 403。
        _bound_space = str(cfg.get("space_id") or "").strip()
        if not _bound_space:
            _avatar_bot(payload.bot_id)
        # 授权绑定（优先7）：带员工身份的调用必须在 visible_bots 名单
        # 且 Space 相符（实际 Space 以员工注册表为准，不信自报）；
        # 无员工身份 = 机主手动调用（root-only 端点），不受绑定限制。
        _claimed = str(payload.bot_id or payload.agent_id or "").strip()
        if _claimed and _claimed != owner and _claimed != "jarvis":
            from src.gateway.vault import agent_space_id

            _actual_space = await _blocking_write(
                owner, "agent_space", lambda: agent_space_id(_claimed))
            if not store.server_visible_to(cfg, _claimed, _actual_space):
                _audit("mcp.external_call_forbidden", principal_id=owner,
                       outcome="deny",
                       details={"server": name, "agent_id": _claimed},
                       correlation_id="")
                raise HTTPException(status_code=403, detail={
                    "code": "mcp_not_allocated",
                    "message": f"员工 {_claimed} 未被授权使用 MCP server"
                    f"「{name}」（不在 visible_bots 名单或 "
                    "Space 不符），拒绝调用。"})
        if _bound_space:
            # 分配门已过（或机主手动）：再查员工存在，未知仍 422。
            _avatar_bot(payload.bot_id)
        tool_name = (payload.tool or "").strip()
        discovered = ((await _load_discovered_async(owner)).get(name) or {}).get("tools", [])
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
            # S3-4 正式审批流 + vault-write-order 两单顺序定版：
            # 提交时先校验/建保险库单，再建（或复用）写单并绑定
            # 员工+Space——两张单一次齐备、响应双单号，机主可任意
            # 顺序批准；两单都批准后带写单 approval_id 回调才执行
            # 一次。保险库引用非法/锁定/条目不存在/身份或 Space
            # 不符在建写单前拒绝，不留孤儿写单。任一单拒绝/过期
            # 都不执行、不消费另一单；暂停恢复只凭写单号，参数与
            # 身份以写单已存值为准，回调体换身份拒绝。
            from src.ai.vault_runtime import preflight_vault_execution
            from src.mcp_client import approval_flow

            claimed_agent = str(payload.agent_id or "").strip()
            if bot_id and claimed_agent and claimed_agent != bot_id:
                raise HTTPException(status_code=422, detail={
                    "code": "approval_identity_mismatch",
                    "message": "agent_id 与 bot_id 不是同一位员工，"
                               "不能把写调用与保险库取用记到两个人头上。"})
            if not payload.approval_id:
                agent_id = claimed_agent or bot_id or owner
                space_id = payload.space_id
                vault_status = "not_required"
                vault_approval_id = ""
                vault_entry_id = None
                from src.ai.vault_runtime import vault_runtime_enabled

                if isinstance(payload.arguments, dict) \
                        and "vault_ref" in payload.arguments \
                        and vault_runtime_enabled():
                    if space_id is not None:
                        # 保险库审批绑员工实际 Space；自报不等直接
                        # 拒绝，避免建一张永远消费不了的单反复暂停。
                        from src.gateway.vault import agent_space_id as _agent_space_id

                        actual_space = await _blocking_write(
                            owner, "agent_space",
                            lambda: _agent_space_id(agent_id))
                        if str(space_id or "") != actual_space:
                            raise HTTPException(status_code=403, detail={
                                "code": "vault_space_mismatch",
                                "message": "space_id 与该员工实际 Space "
                                           "不一致，保险库取用拒绝；"
                                           "请省略 space_id 或传实际值。",
                                "status": "forbidden"})
                    else:
                        from src.gateway.vault import agent_space_id as _agent_space_id2

                        space_id = await _blocking_write(
                            owner, "agent_space",
                            lambda: _agent_space_id2(agent_id))
                    vault_pause = await _blocking_write(
                        owner, "vault_preflight",
                        lambda: preflight_vault_execution(
                            payload.arguments, agent_id=agent_id,
                            space_id=space_id, tool_name=tool_name))
                    if vault_pause is not None:
                        if vault_pause.get("status") \
                                != "awaiting_approval":
                            _audit(
                                "mcp.external_call_vault_paused",
                                principal_id=owner, outcome="deny",
                                details={
                                    "server": name, "tool": tool_name,
                                    "agent_id": agent_id,
                                    "vault_entry_id": vault_pause.get(
                                        "vault_entry_id")},
                                correlation_id="")
                            raise _vault_pause(vault_pause)
                        vault_status = "awaiting_approval"
                        vault_approval_id = str(
                            vault_pause.get("approval_request_id") or "")
                        vault_entry_id = vault_pause.get("vault_entry_id")
                    else:
                        # 已有批准在位（未消费）；执行时才一次性消费。
                        vault_status = "approved"
                record = await _write_call(
                    owner, "request_write_call",
                    approval_flow.request_write_call_async(
                        server=name, tool=tool_name,
                        arguments=payload.arguments,
                        submitted_by=owner, owner_account_id=owner,
                        bot_id=bot_id, agent_id=agent_id,
                        space_id=space_id,
                        vault_approval_request_id=vault_approval_id))
                if bot_id and not record.get("reused"):
                    # 建单即真等待：员工进 awaiting_approval；决定时
                    # workflow.approval.decided 按 inputs.bot_id 解除。
                    # 复用单不重复发事件。
                    from .a2b import emit_approval_event

                    emit_approval_event(
                        record["approval_id"], f"mcp.write:{name}.{tool_name}",
                        "pending", bot_id=bot_id)
                _audit("mcp.external_call_pending_approval", principal_id=owner,
                       outcome="pending",
                       details={"server": name, "tool": tool_name,
                                "approval_id": record["approval_id"],
                                "agent_id": agent_id,
                                "vault_status": vault_status,
                                "vault_approval_request_id":
                                    vault_approval_id,
                                "reused": bool(record.get("reused"))},
                       correlation_id="")
                write_status = str(record.get("status") or "pending")
                if write_status == "approved" \
                        and vault_status != "awaiting_approval":
                    code = "write_tool_pending_approval"
                    message = (
                        f"写单 {record['approval_id']} 已批准"
                        f"{'、保险库批准在位' if vault_status == 'approved' else ''}，"
                        "带 approval_id 再调一次即执行。")
                elif write_status == "approved" \
                        and vault_status == "awaiting_approval":
                    code = "vault_use_pending_approval"
                    message = (
                        f"写单 {record['approval_id']} 已批准，保险库单 "
                        f"{vault_approval_id} 待批；批准后带 approval_id "
                        "再调一次才执行。")
                elif vault_status == "awaiting_approval":
                    code = "write_tool_pending_approval"
                    message = (
                        f"工具「{tool_name}」是写类工具，写单 "
                        f"{record['approval_id']} 与保险库单 "
                        f"{vault_approval_id} 均待批（任意顺序批准）；"
                        "两单都批准后带 approval_id 再调一次才执行。")
                else:
                    code = "write_tool_pending_approval"
                    message = (
                        f"工具「{tool_name}」是写类工具，已生成待批记录 "
                        f"{record['approval_id']}，机主批准后带 approval_id "
                        "再调一次才执行。")
                raise HTTPException(status_code=202, detail={
                    "code": code,
                    "message": message,
                    "approval_id": record["approval_id"],
                    "write_approval_id": record["approval_id"],
                    "write_status": write_status,
                    "vault_status": vault_status,
                    "vault_approval_request_id":
                        vault_approval_id or None,
                    "approval_request_id": vault_approval_id or None,
                    "vault_entry_id": vault_entry_id,
                    "agent_id": agent_id,
                    "space_id": space_id,
                    "reused": bool(record.get("reused"))})
            status = await _write_call(
                owner, "write_call_status",
                approval_flow.write_call_status_async(
                    payload.approval_id))
            if status is None:
                raise HTTPException(status_code=404, detail={
                    "code": "approval_not_found",
                    "message": f"查无此审批单：{payload.approval_id}"})
            if status["server"] != name or status["tool"] != tool_name:
                raise HTTPException(status_code=409, detail={
                    "code": "approval_mismatch",
                    "message": "该审批单批的不是这次调用（server/工具不一致），不能挪用。"})
            # 身份绑定校验先于一切消费：回调换员工/Space/bot 一律
            # 拒绝，写单与保险库批准都不消费。旧单未绑定（agent
            # 为空、space 为 None）按旧口径用回调身份。
            bound_agent = str(status.get("agent_id") or "")
            bound_space = status.get("space_id")
            stored_args = status.get("arguments") or {}
            has_vault_ref = isinstance(stored_args, dict) \
                and "vault_ref" in stored_args
            if bound_agent and claimed_agent \
                    and claimed_agent != bound_agent:
                raise HTTPException(status_code=409, detail={
                    "code": "approval_identity_mismatch",
                    "message": "该写单绑定的是另一位员工，不能换 "
                               "agent_id 回调执行。",
                    "approval_id": payload.approval_id})
            if has_vault_ref and bound_space is not None \
                    and payload.space_id is not None \
                    and str(payload.space_id or "") != str(bound_space):
                raise HTTPException(status_code=409, detail={
                    "code": "approval_identity_mismatch",
                    "message": "该写单绑定的 Space 与回调 space_id "
                               "不一致，不能换 Space 执行。",
                    "approval_id": payload.approval_id})
            bound_bot = str(status.get("bot_id") or "")
            if bound_bot and bot_id and bot_id != bound_bot:
                raise HTTPException(status_code=409, detail={
                    "code": "approval_identity_mismatch",
                    "message": "该写单绑定的员工与回调 bot_id 不一致。",
                    "approval_id": payload.approval_id})
            agent_id = bound_agent or claimed_agent or bot_id or owner
            space_id = bound_space if bound_space is not None \
                else payload.space_id
            if status["status"] != "approved":
                # 拒绝/过期/待批先于保险库预检：不建新保险库单、
                # 不消费已有保险库批准，绝不误写。
                import time as _time

                from src.common.expiry import epoch_expired

                expired = status["status"] == "expired" or (
                    status["status"] == "pending"
                    and status.get("expires_at") is not None
                    and epoch_expired(status["expires_at"],
                                      now=_time.time()))
                raise HTTPException(status_code=409, detail={
                    "code": "write_tool_approval_expired" if expired
                    else "write_tool_not_approved",
                    "message": f"审批单当前状态是 {status['status']}"
                    f"{'（已过决策期限）' if expired else ''}，"
                    "未获批准前不会执行。",
                    "approval_id": payload.approval_id,
                    "write_status": status["status"]})
            if status["executed"]:
                raise HTTPException(status_code=409, detail={
                    "code": "write_tool_already_executed",
                    "message": "该审批单已执行过一次，不会重复执行。",
                    "approval_id": payload.approval_id})

            # 员工已迁 Space：绑定 Space 与实际不等即旧批准失效，
            # 拒绝执行且不消费、不烧 claim（须在新 Space 重新提交
            # 建新两单），不能靠写单冻结的旧 Space 绕过迁移失效。
            from src.ai.vault_runtime import vault_runtime_enabled

            if has_vault_ref and bound_space is not None \
                    and vault_runtime_enabled():
                from src.gateway.vault import agent_space_id as _agent_space_id3

                if await _blocking_write(
                        owner, "agent_space",
                        lambda: _agent_space_id3(agent_id)) \
                        != str(bound_space):
                    _audit("mcp.external_call_vault_paused",
                           principal_id=owner, outcome="deny",
                           details={"server": name, "tool": tool_name,
                                    "approval_id": payload.approval_id,
                                    "agent_id": agent_id,
                                    "reason": "vault_space_mismatch"},
                           correlation_id="")
                    raise HTTPException(status_code=403, detail={
                        "code": "vault_space_mismatch",
                        "message": "该员工已不在写单绑定的 Space，"
                                   "旧保险库批准失效；请重新提交建新单。",
                        "status": "forbidden",
                        "approval_id": payload.approval_id,
                        "write_approval_id": payload.approval_id})
            # claim 前先预检保险库批准（不消费）——未批/已拒/已过期
            # 建（或复用）保险库单暂停，写类 claim 不烧；批准后带
            # 同一 approval_id 回调，执行时 adapter 面一次性消费
            # 注入。预检对象与身份都是写单已存值，非回调体。
            vault_pause = await _blocking_write(
                owner, "vault_preflight",
                lambda: preflight_vault_execution(
                    stored_args, agent_id=agent_id,
                    space_id=space_id, tool_name=tool_name))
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
                raise _vault_pause(
                    vault_pause, write_approval_id=payload.approval_id)

            def _exec(server_: str, tool_: str, arguments_: Dict[str, Any]) -> str:
                from src.mcp_client.bridge import call_external_tool_sync

                def _authorize() -> Dict[str, Any]:
                    # 锁内复核（I/J v28）：排队期间停用/删除/撤销
                    # 分配，轮到执行时即拒，工具不碰 adapter。
                    _fresh_now = store.get_server(name)
                    _agent_now = agent_id if agent_id != owner else ""
                    if _fresh_now is None or \
                            not store.server_enabled(_fresh_now) or \
                            not store.server_visible_to(
                                _fresh_now, _agent_now,
                                space_id if _agent_now else None):
                        raise PermissionError(
                            f"MCP server「{name}」已停用/删除或该员工"
                            "分配已撤销，写调用拒绝执行，审批单未消费。")
                    return _fresh_now

                return call_external_tool_sync(
                    cfg, tool_, arguments_,
                    agent_id=agent_id, space_id=space_id,
                    authorize=_authorize)

            from src.adapters.mcp.mcp_adapter import MCPVaultError

            exec_bot = str(status.get("bot_id") or "") or bot_id
            if exec_bot:
                from .a2b import emit_approval_event

                emit_approval_event(
                    payload.approval_id, f"mcp.write:{name}.{tool_name}",
                    "approved", bot_id=exec_bot)
            # 执行前新鲜复核：批准后 server 被停用/删除/撤销分配，
            # 下一次回调即拒且不烧 claim（撤销即失效）。
            _fresh = await _get_server_async(name, owner)
            _exec_agent = agent_id if agent_id != owner else ""
            if _fresh is None or not store.server_enabled(_fresh) or \
                    not store.server_visible_to(
                        _fresh, _exec_agent,
                        space_id if _exec_agent else None):
                raise HTTPException(status_code=403, detail={
                    "code": "mcp_revoked",
                    "message": f"MCP server「{name}」已停用/删除或该员工"
                    "分配已撤销，写调用拒绝执行，审批单未消费。"})
            _tool_started(exec_bot, tool_name)
            try:
                # MCPVaultError 在工具调用前抛出（adapter 连接后、
                # 调用前解析保险库）：工具确定未执行，claim 释放，
                # 预检与执行之间保险库被锁/批准被别处消费/过期也
                # 不丢写单，暂停解除后同一 approval_id 恢复。
                from src.mcp_client.bridge import (
                    MCPRevokedError, MCPServerBusyError)

                outcome = await _write_call(
                    owner, "execute_write_call",
                    approval_flow.execute_write_call_async(
                        payload.approval_id, executor=_exec,
                        actor=owner,
                        # 队列满 busy、排队期间撤销与保险库暂停同口径：
                        # 工具确定未执行，释放 claim，同一写单稍后可
                        # 重试不烧单。
                        pause_exceptions=(MCPVaultError,
                                          MCPServerBusyError,
                                          MCPRevokedError)),
                    map_timeout=False)
            except MCPServerBusyError as exc:
                _tool_finished(exec_bot, tool_name, False)
                _audit("mcp.external_call_busy", principal_id=owner,
                       outcome="deny",
                       details={"server": name, "tool": tool_name,
                                "approval_id": payload.approval_id},
                       correlation_id="")
                raise HTTPException(status_code=503, detail={
                    "code": "mcp_server_busy", "retryable": True,
                    "message": f"{exc}；审批单未消费，可稍后重试。"}) \
                    from exc
            except MCPRevokedError as exc:
                _tool_finished(exec_bot, tool_name, False)
                _audit("mcp.external_call_revoked", principal_id=owner,
                       outcome="deny",
                       details={"server": name, "tool": tool_name,
                                "approval_id": payload.approval_id},
                       correlation_id="")
                raise HTTPException(status_code=403, detail={
                    "code": "mcp_revoked",
                    "message": f"{exc}"}) from exc
            except MCPVaultError as exc:
                _tool_finished(exec_bot, tool_name, False)
                _audit("mcp.external_call_vault_paused",
                       principal_id=owner,
                       outcome="pending"
                       if exc.payload.get("status") == "awaiting_approval"
                       else "deny",
                       details={"server": name, "tool": tool_name,
                                "approval_id": payload.approval_id,
                                "vault_approval_request_id":
                                    exc.payload.get(
                                        "approval_request_id")},
                       correlation_id="")
                raise _vault_pause(
                    exc.payload,
                    write_approval_id=payload.approval_id) from exc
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

        # 秘钥解析隔离（I/J v34，v33 discover 同类）：保险库
        # 阻塞读此前在本 async 端点 loop 内同步执行，慢秘钥
        # 堵住全部请求且挂死无界。走有界线程池+时限（配置
        # timeout 钳 60s），满员 503 retryable 不碰外部
        # server，超时/解析失败 403 fail-closed。
        from src.common.mcp_value import mcp_timeout_or_none
        from src.mcp_client.bridge import MCPServerBusyError, resolve_server_secrets_async

        secret_budget = min(
            mcp_timeout_or_none(cfg.get("timeout")) or 30.0, 60.0)
        try:
            cfg = await resolve_server_secrets_async(
                cfg, space_id=payload.space_id,
                timeout_s=secret_budget)
        except MCPServerBusyError as exc:
            _audit("mcp.external_call_busy", principal_id=owner,
                   outcome="deny",
                   details={"server": name, "tool": tool_name,
                            "error": str(exc)},
                   correlation_id="")
            raise HTTPException(status_code=503, detail={
                "code": "mcp_server_busy", "retryable": True,
                "message": str(exc)}) from exc
        except Exception as exc:  # noqa: BLE001 - fail-closed 人话
            raise HTTPException(status_code=403, detail={
                "code": "mcp_secret_unavailable",
                "message": str(exc) or "秘钥解析超时"}) from exc
        adapter = MCPAdapter({name: MCPServerConfig.from_store_cfg(cfg)})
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
            # 有界断开（I/J v30 同类）：挂死不拖住已完成调用的
            # 响应，抛错不掩盖成功/原始异常。
            from src.mcp_client.bridge import disconnect_adapter_bounded

            await disconnect_adapter_bounded(adapter)
        _tool_finished(bot_id, tool_name, True)
        texts = [getattr(c, "text", "") for c in (result.content or [])]
        _audit("mcp.external_call", principal_id=owner, outcome="success",
               details={"server": name, "tool": tool_name, "kind": kind},
               correlation_id="")
        return {"server": name, "tool": tool_name, "kind": kind,
                "source": f"mcp:{name}",
                "result": "\n".join(t for t in texts if t)}

    return router
