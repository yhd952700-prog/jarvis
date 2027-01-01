"""
MCP (Model Context Protocol) Adapter for Jarvis AI OS
Enables integration with external tools and resources via MCP servers.

实现已从 `mcp` 原始 SDK 的 `stdio_client` + `ClientSession` 换成 **FastMCP**
（fastmcp-slim 4.1.2，Apache-2.0）。对外方法签名、配置结构（`configs/mcp/servers.json`）
与策略约束保持不变，调用方无需改动。三类能力：

1. ``transport="stdio"``：本地子进程，行为与旧实现一致（命令必须过白名单）；
2. ``transport="http"``：远程 streamable HTTP，可选 Bearer token / OAuth；
3. ``build_mcp_server()``：把贾维斯现有工具反向暴露成 MCP Server（当前暴露
   ``memory.search`` 与 ``system.status`` 两个 capability）。

接线状态（2026-11-13，7-3 Step 1）：**内部只读工具已接进网关**。
``POST /v1/mcp/call``（``src/gateway/mcp.py``，Owner 专属、受
``JARVIS_MCP_ADAPTER_ENABLED`` 开关控制）可调通进程内 MCP Server 的
``memory.search`` / ``system.status``（见 ``call_internal_tool``，走真实
FastMCP 客户端 + 进程内传输）。开关关闭时 503、不静默。聊天主循环尚未
自动调 MCP 工具（不在 make_tools 里），外部 MCP Server 仍默认不启用。
server 注册的唯一权威是 ``src/mcp_client/store.py``（校验/vault 迁移/
Space 绑定/原子写）；本适配层只做 FastMCP 协议会话与工具发现/调用，
不再自带第二套配置注册表（2026-12-19 MCP 唯一权威批删除旧 load/save/
add/remove、全局单例与子进程健康检查死面）。
"""

from __future__ import annotations

import asyncio
import logging
import os
import re
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import httpx
from fastmcp import Client
from fastmcp.client.transports import StdioTransport, StreamableHttpTransport
from fastmcp.server import FastMCP
from fastmcp.tools import FunctionTool
from mcp.types import CallToolResult, Tool

from ...brand import BRAND_LOCKUP
from ...common.background_blocking import (
    BackgroundBlockingBusy, run_background_blocking)
from ...common.mcp_value import (
    mcp_args_or_none, mcp_mapping_or_none, mcp_name_or_none,
    mcp_timeout_or_none, mcp_tool_name_or_none, mcp_transport_or_none,
    mcp_url_or_none,
)
from ...common.redaction import redact_log_text

logger = logging.getLogger(__name__)

# 接线状态：网关 /v1/mcp/call 已能调通内部只读工具（7-3 Step 1）。
# 聊天主循环尚未自动调 MCP 工具，外部 MCP Server 仍默认不启用。
MCP_WIRING_STATUS = "internal-callable"

#: 网关可调的内部 MCP 工具白名单（与 build_mcp_server 的暴露清单同一批，
#: 只读两个；再加工具要先过技能分级与审批，不能悄悄扩）。
MCP_INTERNAL_TOOLS = ("memory.search", "system.status")


class MCPDisabledError(RuntimeError):
    """MCP 开关未开（JARVIS_MCP_ADAPTER_ENABLED 默认关）：调工具前先开。"""


class MCPToolError(RuntimeError):
    """内部 MCP 工具调用本身返回了错误（不含开关未开、未知工具、超时）。"""


class MCPVaultError(RuntimeError):
    """保险库引用未放行（vault-mcp）：工具未执行，payload 为暂停/拒绝结果。

    ``payload["status"]`` 为 ``awaiting_approval``（审批已建/复用，
    批准后重试同一调用）或 ``forbidden``（锁定/条目或字段不存在/
    引用非法/无员工身份）。payload 绝不含明文。
    """

    def __init__(self, payload: Dict[str, Any]):
        self.payload = dict(payload)
        super().__init__(
            str(payload.get("error") or "保险库取用未放行，工具未执行"))


# 显式开关。默认关闭 —— 打开后聊天/网关 MCP 面才会真正建立连接。
MCP_ADAPTER_ENABLED_ENV = "JARVIS_MCP_ADAPTER_ENABLED"

# STDIO 传输会直接执行配置里的 command 字符串（即便连接失败报错，底层命令也已执行
# ——OX Security 2026 披露的架构级缺陷，影响 20 万+ 实例；Anthropic 称「行为符合
# 预期」，拒绝修改协议）。因此在配置透传之前加一道命令白名单：只允许已知的解释器
# 与包运行器，禁止任意可执行文件。可用逗号分隔覆盖。
MCP_STDIO_ALLOWLIST_ENV = "JARVIS_MCP_STDIO_ALLOWED_COMMANDS"
DEFAULT_STDIO_ALLOWED_COMMANDS = (
    "python", "python3", "py", "node", "npx", "uv", "uvx", "docker",
)

# server 模式暴露的 capability 白名单（对应 kernel_tools.make_tools 的 capability）。
# 其余 kernel_tools 工具（审计查询、受限 Python 计算、文件世界接口等）刻意不暴露：
# 它们的执行面需要 Policy 执法链与沙箱前置条件。
MCP_SERVER_EXPOSED_CAPABILITIES = ("memory.search", "system.status")


class MCPFailureReason(StrEnum):
    """连接失败的可区分原因（禁止把不同故障混成一个布尔 False）。"""

    TIMEOUT = "timeout"
    AUTH = "auth"
    PROTOCOL = "protocol_mismatch"
    UPSTREAM_5XX = "upstream_5xx"
    NOT_FOUND = "not_found"
    COMMAND_NOT_ALLOWED = "command_not_allowed"
    CONNECT = "connect_failed"


class MCPConnectionError(Exception):
    """带分类原因的 MCP 连接异常。"""

    def __init__(
        self,
        server: str,
        reason: MCPFailureReason,
        detail: str = "",
    ) -> None:
        self.server = server
        self.reason = reason
        self.detail = detail
        super().__init__(f"MCP server '{server}' 连接失败 [{reason.value}]: {detail}")


@dataclass
class MCPServerConfig:
    """Configuration for an MCP server.

    兼容旧配置：``transport`` 缺省为 stdio，``command``/``args`` 仍是 stdio 路径的
    主字段；http 路径使用 ``url``（可选 ``headers`` 带 Bearer token、``auth="oauth"``）。
    """

    name: str
    command: str = ""
    args: List[str] = field(default_factory=list)
    env: Optional[Dict[str, str]] = None
    enabled: bool = True
    transport: str = "stdio"
    url: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    auth: Optional[str] = None
    timeout: float = 30.0

    def __post_init__(self) -> None:
        # 执行配置形状判定（mcp-check）：直构与 from_store 同口径。
        # enabled="false" 真值启用、args 裸串逐字拆给子进程、
        # timeout 垃圾迟崩、name list repr 身份一律构造拒绝。
        name = mcp_name_or_none(self.name)
        if name is None:
            raise ValueError("MCP server name 不合法。")
        self.name = name
        if not isinstance(self.command, str):
            raise ValueError("MCP server command 必须是字符串。")
        self.command = self.command.strip()
        args = mcp_args_or_none(self.args if self.args is not None else [])
        if args is None:
            raise ValueError("MCP server args 必须是字符串数组。")
        self.args = args
        for field_name in ("env", "headers"):
            mapping = getattr(self, field_name)
            if mapping is not None:
                judged = mcp_mapping_or_none(mapping)
                if judged is None:
                    raise ValueError(
                        f"MCP server {field_name} 必须是字符串键值对对象。")
                setattr(self, field_name, judged)
        if not isinstance(self.enabled, bool):
            raise ValueError("MCP server enabled 必须是布尔值。")
        transport = mcp_transport_or_none(self.transport or "stdio")
        if transport is None:
            raise ValueError("MCP server transport 只支持 stdio/http。")
        self.transport = transport
        if self.url:
            url = mcp_url_or_none(self.url)
            if url is None:
                raise ValueError("MCP server url 不合法。")
            self.url = url
        else:
            self.url = None
        if self.auth not in (None, "", "oauth"):
            raise ValueError("MCP server auth 只支持 oauth（或留空）。")
        self.auth = self.auth or None
        timeout = mcp_timeout_or_none(self.timeout)
        if timeout is None:
            raise ValueError("MCP server timeout 必须是有限正秒数。")
        self.timeout = timeout

    @classmethod
    def from_store_cfg(cls, cfg: Dict[str, Any]) -> "MCPServerConfig":
        """store 注册条目 -> 执行配置的唯一转换（三处手写副本已收敛）。

        调用面（网关/bridge）已做启用与授权新鲜复核，执行配置恒
        ``enabled=True``；Space/visible_bots 是注册权威字段，不进
        协议层。cfg 须是已解析 vault 引用的副本（resolve_server_secrets）。
        """
        if not isinstance(cfg, dict):
            raise ValueError("MCP server 配置必须是对象。")
        return cls(
            name=cfg.get("name"),
            command=cfg.get("command") or "",
            args=cfg.get("args") or [],
            env=cfg.get("env"),
            enabled=True,
            transport=cfg.get("transport") or "stdio",
            url=cfg.get("url"),
            headers=cfg.get("headers"),
            auth=cfg.get("auth"),
            timeout=cfg.get("timeout", 30.0),
        )


def is_adapter_enabled() -> bool:
    """适配层运行时开关（默认关闭）。"""
    # flag-check: switch judgement sole authority env_flag.
    from ...common.env_parse import env_flag
    return env_flag(MCP_ADAPTER_ENABLED_ENV, default=False)


def _stdio_allowlist() -> set[str]:
    raw = os.getenv(MCP_STDIO_ALLOWLIST_ENV, "")
    names = [n.strip().lower() for n in raw.split(",") if n.strip()]
    return set(names) or set(DEFAULT_STDIO_ALLOWED_COMMANDS)


def _command_basename(command: str) -> str:
    name = Path(command).name.lower()
    return name[:-4] if name.endswith(".exe") else name


class MCPAdapter:
    """
    MCP Client Adapter - manages connections to multiple MCP servers.
    Provides unified interface for tools, resources, and prompts.
    """

    def __init__(self, servers: Optional[Dict[str, MCPServerConfig]] = None):
        # 注册权威在 mcp_client.store；适配器只持有调用面给的执行配置。
        if servers is not None and not isinstance(servers, dict):
            raise ValueError("MCP servers 必须是配置对象映射。")
        judged: Dict[str, MCPServerConfig] = {}
        for key, config in (servers or {}).items():
            name = mcp_name_or_none(key)
            if name is None or not isinstance(config, MCPServerConfig):
                raise ValueError("MCP servers 键名/配置形状不合法。")
            judged[name] = config
        if len(judged) > 1000:
            raise ValueError("MCP servers 数量超限。")
        self.servers: Dict[str, MCPServerConfig] = judged
        self.sessions: Dict[str, Client] = {}
        self._tools_cache: Dict[str, List[Tool]] = {}
        self._connection_errors: Dict[str, MCPConnectionError] = {}

    def get_connection_error(self, name: str) -> Optional[MCPConnectionError]:
        """返回某 server 最近一次连接失败的分类原因（成功连接后清空）。"""
        return self._connection_errors.get(name)

    # ---------------------------------------------------------- transport 构建
    def _build_transport(self, config: MCPServerConfig):
        transport = (config.transport or "stdio").strip().lower()
        if transport in ("http", "streamable-http", "streamable_http"):
            if not config.url:
                raise MCPConnectionError(
                    config.name,
                    MCPFailureReason.CONNECT,
                    "transport=http 但未配置 url",
                )
            return StreamableHttpTransport(
                url=config.url,
                headers=config.headers,
                auth=config.auth,
            )
        if transport != "stdio":
            raise MCPConnectionError(
                config.name,
                MCPFailureReason.CONNECT,
                f"不支持的 transport: {config.transport}",
            )

        command = config.command or ""
        if not command:
            raise MCPConnectionError(
                config.name, MCPFailureReason.CONNECT, "transport=stdio 但未配置 command"
            )
        if _command_basename(command) not in _stdio_allowlist():
            raise MCPConnectionError(
                config.name,
                MCPFailureReason.COMMAND_NOT_ALLOWED,
                f"command '{_command_basename(command)}' 不在白名单内"
                f"（可用 {MCP_STDIO_ALLOWLIST_ENV} 覆盖）",
            )
        return StdioTransport(command=command, args=list(config.args or []), env=config.env)

    # -------------------------------------------------------------- connection
    async def connect_server(self, name: str) -> bool:
        """Connect to a specific MCP server.

        返回 False 时原因不会丢失：``get_connection_error(name)`` 给出
        TIMEOUT / AUTH / PROTOCOL / UPSTREAM_5XX / NOT_FOUND / COMMAND_NOT_ALLOWED /
        CONNECT 之一，同时以结构化日志告警。
        """
        if name not in self.servers:
            raise MCPConnectionError(
                name, MCPFailureReason.NOT_FOUND,
                "未在 MCP 配置中找到该 server；请先在 servers.json 中配置后重试",
            )

        if not self.servers[name].enabled:
            raise MCPConnectionError(
                name, MCPFailureReason.CONNECT,
                "该 server 在配置中被禁用（enabled=false）；请改为 true 后重试",
            )

        if name in self.sessions:
            return True  # Already connected

        config = self.servers[name]
        client: Optional[Client] = None

        try:
            # 传输构建也在 try 内：命令白名单拒绝属于连接失败的一种，必须走同一个
            # 分类 + 结构化日志出口（且此时还没有任何子进程被拉起）。
            client = Client(
                self._build_transport(config),
                name=config.name,
                timeout=config.timeout,
                init_timeout=config.timeout,
            )
            await client.__aenter__()
            # 工具发现是连接判定的一部分：tools/list 失败即连接失败
            # （fail-closed），绝不伪装成「已连接、零工具」。
            self._tools_cache[name] = list(await client.list_tools())
        except Exception as exc:  # noqa: BLE001 - 需要按原因分类，不能直接放行
            error = await self._classify_failure(config, exc)
            self._connection_errors[name] = error
            self._tools_cache.pop(name, None)
            logger.warning(
                "MCP 连接失败",
                extra={
                    "event": "mcp.connect.failed",
                    "mcp_server": name,
                    "transport": config.transport,
                    "reason": error.reason.value,
                    "detail": _redact_text(error.detail),
                },
            )
            if client is not None:
                try:
                    await client.__aexit__(None, None, None)
                except Exception:  # noqa: BLE001 - 清理失败不应掩盖原始原因
                    logger.debug(
                        "MCP 连接清理失败",
                        extra={"event": "mcp.connect.cleanup_failed", "mcp_server": name},
                    )
            return False

        self.sessions[name] = client
        self._connection_errors.pop(name, None)
        logger.info(
            "MCP 已连接",
            extra={"event": "mcp.server.connected", "mcp_server": name,
                   "transport": config.transport},
        )
        return True

    async def disconnect_server(self, name: str) -> None:
        """Disconnect from a specific MCP server."""
        if name in self.sessions:
            client = self.sessions.pop(name)
            try:
                await client.__aexit__(None, None, None)
            except Exception as exc:  # noqa: BLE001 - 断开失败不应拖垮其余 server
                logger.warning(
                    "MCP 断开失败",
                    extra={"event": "mcp.disconnect.failed", "mcp_server": name,
                           "detail": redact_log_text(str(exc))[:500]},
                )

        self._tools_cache.pop(name, None)
        self._connection_errors.pop(name, None)

    async def connect_all(self) -> Dict[str, bool]:
        """Connect to all enabled servers."""
        results = {}
        for name, config in self.servers.items():
            if config.enabled:
                results[name] = await self.connect_server(name)
            else:
                results[name] = False
        return results

    async def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        for name in list(self.sessions.keys()):
            await self.disconnect_server(name)

    async def list_tools(self, server_name: Optional[str] = None) -> Dict[str, List[Tool]]:
        """工具发现（FastMCP tools/list 为唯一判定）；失败抛错不回空伪装。"""
        if server_name is None:
            return {k: list(v) for k, v in self._tools_cache.items()}
        if server_name not in self._tools_cache:
            client = self.sessions.get(server_name)
            if client is None:
                raise MCPConnectionError(
                    server_name, MCPFailureReason.CONNECT,
                    "尚未连接该 server，无法做工具发现")
            self._tools_cache[server_name] = list(await client.list_tools())
        return {server_name: list(self._tools_cache[server_name])}

    async def call_tool(
        self, server_name: str, tool_name: str, arguments: Dict[str, Any],
        *, agent_id: str = "", space_id: Optional[str] = None,
    ) -> CallToolResult:
        """Call a tool on a specific server.

        断线/超时不再以裸异常冒泡：
        * 未连接时先尝试自动连接一次（配置存在且 enabled）；
        * 调用失败时按原因分类，并断开后重连（只修复后续调用的会话状态，
          **不自动重放本次调用**，避免有副作用工具被执行两次）；
        * 抛出的 ``MCPConnectionError`` 带中文 ``detail``，调用方可直接展示。

        保险库（vault-bypass-claim）：arguments 带 vault_ref 时
        按 agent_id+space_id claim 解析（绑条目审批只认领）；
        未批抛 MCPVaultError 暂停建审批、工具不执行（连接后
        claim、调用前 finalize，连接/复核失败 release 不烧
        批准）；明文只进
        发给目标 server 的执行参数，结果/错误/日志返回前脱敏；
        flag 关原样透传。
        """
        if mcp_tool_name_or_none(tool_name) is None:
            raise ValueError("MCP 工具名不合法。")
        if not isinstance(arguments, dict):
            raise ValueError("MCP 工具 arguments 必须是对象。")
        client = self.sessions.get(server_name)
        if not client:
            if server_name in self.servers:
                await self.connect_server(server_name)
                client = self.sessions.get(server_name)
            if not client:
                stored = self._connection_errors.get(server_name)
                if stored is not None:
                    raise stored
                raise MCPConnectionError(
                    server_name, MCPFailureReason.CONNECT,
                    "尚未连接该 server，且自动连接失败；请检查配置或先调用 connect_server",
                )

        config = self.servers.get(server_name)
        # 连接已建立后才 claim（连接失败不认领）；call 前
        # finalize，复核/租约失败 release+MCPVaultError 暂停，
        # 工具确定未执行。call 抛出后工具可能已在 server 执行，
        # at-most-once complete 不 release、不自动重放。
        exec_arguments, secret_values, claim_ids = \
            _prepare_vault_arguments(
                arguments, agent_id=agent_id, space_id=space_id,
                tool_name=tool_name)
        _finalize_vault_arguments(
            claim_ids, agent_id=agent_id, space_id=space_id)
        try:
            result = await client.call_tool(tool_name, exec_arguments)
        except Exception as exc:  # noqa: BLE001 - 必须分类并尝试恢复会话
            _complete_vault_arguments(claim_ids, agent_id=agent_id)
            if config is not None:
                error = await self._classify_failure(config, exc)
            else:
                error = MCPConnectionError(
                    server_name, MCPFailureReason.CONNECT, _exception_text(exc)
                )
            if secret_values:
                # 底层异常可能回显注入明文：存档/日志/抛出前精确脱敏。
                from ...ai.vault_runtime import scrub_secrets

                error.detail = scrub_secrets(error.detail, secret_values)
            self._connection_errors[server_name] = error
            logger.warning(
                "MCP 工具调用失败",
                extra={
                    "event": "mcp.call.failed",
                    "mcp_server": server_name,
                    "mcp_tool": tool_name,
                    "reason": error.reason.value,
                    "detail": _redact_text(error.detail),
                },
            )
            # 断开坏会话并尝试重连，让下一次调用可用；本次不重放。
            await self.disconnect_server(server_name)
            reconnected = False
            if config is not None and config.enabled:
                try:
                    reconnected = await self.connect_server(server_name)
                except Exception:  # noqa: BLE001 - 重连失败原因已记录
                    reconnected = False
            detail = (
                f"{error.detail}；已{'自动重连成功' if reconnected else '尝试自动重连失败'}，"
                "请重试本次工具调用（本次未自动重放，避免副作用重复执行）"
            )
            # from None：原异常文本可能含注入明文，不进上层日志链。
            raise MCPConnectionError(
                server_name, error.reason, detail) from (
                None if secret_values else exc)

        _complete_vault_arguments(claim_ids, agent_id=agent_id)
        # FastMCP 客户端返回其自有结果类型；转换回 mcp.types.CallToolResult，
        # 保持本适配器对外契约不变；注入明文回显先脱敏。
        return _scrub_call_result(CallToolResult(
            content=result.content,
            structured_content=result.structured_content,
            is_error=result.is_error,
        ), secret_values)

    # -------------------------------------------------------- error classification
    async def _classify_failure(
        self, config: MCPServerConfig, exc: BaseException
    ) -> MCPConnectionError:
        """把底层异常映射为可区分原因；HTTP 路径再用状态码探针细化。"""
        if isinstance(exc, MCPConnectionError):
            return exc

        detail = _exception_text(exc)
        if _looks_like_timeout(exc):
            return MCPConnectionError(config.name, MCPFailureReason.TIMEOUT, detail)

        if (config.transport or "stdio").strip().lower() in (
            "http", "streamable-http", "streamable_http",
        ):
            try:
                probe = await run_background_blocking(
                    self._probe_http_status, config)
            except BackgroundBlockingBusy:
                # Probe pool full: fall back to classifying from the
                # original exception instead of queueing another
                # hung-target probe thread.
                probe = None
            if probe is not None:
                reason, probe_detail = probe
                return MCPConnectionError(config.name, reason, probe_detail or detail)

        if _looks_like_protocol(exc, detail):
            return MCPConnectionError(config.name, MCPFailureReason.PROTOCOL, detail)
        return MCPConnectionError(config.name, MCPFailureReason.CONNECT, detail)

    def _probe_http_status(
        self, config: MCPServerConfig
    ) -> Optional[tuple[MCPFailureReason, str]]:
        """用一次轻量 HTTP 探针拿到状态码，区分认证失败与上游 5xx。

        FastMCP 客户端把 401 与 500 都折成 ``MCPError(-32603, 'Server returned an
        error response')``，异常里不含状态码，只能靠探针还原。
        探针只读状态码、不携带业务载荷；连接不上或探针超时返回 None，由调用方按
        原始异常归类。
        """
        if not config.url:
            return None
        # timeout-check-c: tampered config timeout read
        # nan/negative or crashed the probe; judge at use.
        timeout = min(mcp_timeout_or_none(config.timeout) or 30.0, 5.0)
        try:
            from src.common.http_client import http_request

            response = http_request(
                "GET",
                config.url,
                headers=config.headers,
                timeout=timeout,
                follow_redirects=False,
            )
        except httpx.InvalidURL:
            # 环境代理变量畸形时（例如 NO_PROXY 含裸 ::1，httpx 会拼出
            # all://*[::1] 这种非法挂载），httpx 在建 Client 时即抛 InvalidURL，
            # 与目标服务无关；探针只读状态码，改直连（trust_env=False）再试一次。
            # 注意 InvalidURL 不是 HTTPError 的子类，下面两个 except 接不住它。
            try:
                response = http_request(
                    "GET",
                    config.url,
                    headers=config.headers,
                    timeout=timeout,
                    follow_redirects=False,
                    trust_env=False,
                )
            except httpx.TimeoutException:
                return (MCPFailureReason.TIMEOUT, "连接探针超时")
            except httpx.HTTPError as exc:
                return (MCPFailureReason.CONNECT, f"连接探针失败: {exc}")
            except httpx.InvalidURL as exc:
                return (MCPFailureReason.CONNECT, f"连接探针失败: {exc}")
        except httpx.TimeoutException:
            return (MCPFailureReason.TIMEOUT, "连接探针超时")
        except httpx.HTTPError as exc:
            return (MCPFailureReason.CONNECT, f"连接探针失败: {exc}")

        status = response.status_code
        if status in (401, 403):
            return (MCPFailureReason.AUTH, f"HTTP {status}（认证/授权失败）")
        if status == 404:
            return (MCPFailureReason.NOT_FOUND, "HTTP 404（endpoint 不存在）")
        if status >= 500:
            return (MCPFailureReason.UPSTREAM_5XX, f"HTTP {status}（上游错误）")
        return None


#: 日志里可能出现的凭据形态。远程 server 允许把 token 放在 URL query 或 header 中，
#: 连接失败时底层异常文本可能带出完整 URL，因此落日志前统一打码（只写诊断信息）。
_SECRET_PATTERNS = (
    re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer\s*)?)[^\s,;'\"]+"),
    re.compile(r"(?i)(bearer\s+)[^\s,;'\"]+"),
    re.compile(r"(?i)((?:api[_-]?key|access_token|token|secret|password)\s*=\s*)[^\s&,;'\"]+"),
)


def _redact_text(text: str) -> str:
    """把日志文本里的凭据值替换为 ``[REDACTED]``。"""
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(r"\1[REDACTED]", text)
    return text


def _prepare_vault_arguments(
    arguments: Dict[str, Any],
    *,
    agent_id: str = "",
    space_id: Optional[str] = None,
    tool_name: str = "",
) -> tuple[Dict[str, Any], List[str], List[str]]:
    """MCP 执行面 claim 解析 vault_ref（vault-bypass-claim）。

    flag 关/无引用原样透传（claim_ids 空）；未批/拒绝抛
    MCPVaultError 且工具不执行；已批只 claim 认领不烧，明文只
    进执行参数副本——外部 MCP 即发给目标 server 本身，原
    arguments 不变。调用方须在真正 call 前
    ``_finalize_vault_arguments``、call 返回后
    ``_complete_vault_arguments``；call 前失败 release 恢复。
    """
    from ...ai.vault_runtime import prepare_vault_execution_claimed

    exec_args, secrets, _sensitive, error, claim_ids = \
        prepare_vault_execution_claimed(
            arguments, agent_id=agent_id, space_id=space_id,
            tool_name=tool_name)
    if error is not None:
        raise MCPVaultError(error)
    return exec_args, secrets, claim_ids


def _finalize_vault_arguments(
    claim_ids: List[str], *, agent_id: str = "",
    space_id: Optional[str] = None,
) -> None:
    """call 前复核锁/迁 Space + finalize；失败 release 并暂停。

    抛 MCPVaultError 表示工具确定未执行（网关写 claim 可按
    暂停异常释放恢复）；payload 绝不含明文。
    """
    if not claim_ids:
        return
    from ...ai.vault_runtime import finalize_vault_execution

    error = finalize_vault_execution(
        claim_ids, agent_id=agent_id, space_id=space_id)
    if error is not None:
        raise MCPVaultError(error)


def _release_vault_arguments(
    claim_ids: List[str], *, agent_id: str = "", reason: str = "",
) -> None:
    if claim_ids:
        from ...ai.vault_runtime import release_vault_claims

        release_vault_claims(
            claim_ids, agent_id=agent_id,
            reason=reason or "mcp_call_not_started")


def _complete_vault_arguments(
    claim_ids: List[str], *, agent_id: str = "",
) -> None:
    if claim_ids:
        from ...ai.vault_runtime import complete_vault_claims

        complete_vault_claims(claim_ids, agent_id=agent_id)


def _scrub_call_result(result: Any, secrets: List[str]) -> Any:
    """工具结果返回前按注入明文精确脱敏（content 文本+结构化）。"""
    if not secrets:
        return result
    from ...ai.vault_runtime import scrub_secrets

    content = []
    for item in getattr(result, "content", None) or []:
        text = getattr(item, "text", None)
        if isinstance(text, str) and text:
            scrubbed = scrub_secrets(text, secrets)
            if scrubbed != text:
                try:
                    item = item.model_copy(update={"text": scrubbed})
                except Exception:  # noqa: BLE001 - 非 pydantic 内容块
                    try:
                        item.text = scrubbed
                    except Exception:  # noqa: BLE001 - 脱不掉就丢弃该块
                        continue
        content.append(item)
    return CallToolResult(
        content=content,
        structured_content=scrub_secrets(
            getattr(result, "structured_content", None), secrets),
        is_error=bool(getattr(result, "is_error", False)),
    )


def _exception_leaves(exc: BaseException) -> List[BaseException]:
    """展开 ExceptionGroup，拿到真正的原因。"""
    leaves: List[BaseException] = []
    inner = getattr(exc, "exceptions", None)
    if inner:
        for sub in inner:
            leaves.extend(_exception_leaves(sub))
        return leaves
    leaves.append(exc)
    return leaves


def _exception_text(exc: BaseException) -> str:
    return " | ".join(
        f"{type(leaf).__name__}: {leaf}" for leaf in _exception_leaves(exc)
    )


def _looks_like_timeout(exc: BaseException) -> bool:
    for leaf in _exception_leaves(exc):
        if isinstance(leaf, (TimeoutError, asyncio.TimeoutError, httpx.TimeoutException)):
            return True
        text = str(leaf).lower()
        if "timeout" in text or "timed out" in text:
            return True
    return False


def _looks_like_protocol(exc: BaseException, detail: str) -> bool:
    lowered = detail.lower()
    markers = (
        "unexpected content type",
        "unsupported protocol",
        "protocol version",
        "failed to initialize server session",
        "invalid request",
    )
    if any(marker in lowered for marker in markers):
        return True
    return any(getattr(leaf, "code", None) == -32600 for leaf in _exception_leaves(exc))


# ---------------------------------------------------------------- server 模式
def build_mcp_server(
    principal: str,
    status_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    *,
    name: str = "jarvis-ai-os",
) -> FastMCP:
    """把贾维斯现有工具反向暴露为 MCP Server。

    当前只暴露 ``MCP_SERVER_EXPOSED_CAPABILITIES``（memory.search / system.status），
    其余 kernel_tools 工具（审计查询、受限 Python 计算、文件世界接口等）**不暴露**，
    因为它们的执行面需要 Policy 执法链与沙箱前置条件（见模块顶部说明）。

    ``status_fn`` 为 None 时 ``system.status`` 仍会暴露，但返回不可用说明而不是伪造状态。
    """
    # 惰性导入：避免适配层被 import 时拉起记忆/审计内核（也为避免潜在循环导入）。
    from ...ai.tools.kernel_tools import make_tools

    tools = {t.capability: t for t in make_tools(principal, status_fn)}
    tools = {k: v for k, v in tools.items() if not k.startswith("automation.")}
    server = FastMCP(name=name, instructions=f"{BRAND_LOCKUP} 内置工具（只读，风险 LOW）")

    if "memory.search" in tools:
        tool = tools["memory.search"]

        def memory_search(query: str) -> str:
            return tool.fn(query)

        server.add_tool(
            FunctionTool.from_function(
                memory_search,
                name="memory.search",
                description=tool.description,
            )
        )

    if status_fn is not None:
        tool = tools["system.status"]

        def system_status() -> str:
            return tool.fn()

        server.add_tool(
            FunctionTool.from_function(
                system_status,
                name="system.status",
                description=tool.description,
            )
        )

    return server


async def call_internal_tool(
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
    principal: str = "",
    *,
    status_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    timeout: float = 30.0,
    agent_id: str = "",
    space_id: Optional[str] = None,
) -> str:
    """经真实 MCP 协议调一次内部只读工具（7-3 Step 1）。

    链路：``build_mcp_server()``（进程内 FastMCP Server，只暴露
    ``memory.search`` / ``system.status``）→ FastMCP ``Client``（进程内传输）
    → ``call_tool``。不是直接调 ``tool.fn``：协议层（序列化 / 工具分发 /
    错误形态）真实走了一遍，调不通就是调不通，不伪装成功。

    开关关闭（默认）时抛 :class:`MCPDisabledError`（网关侧译为 503），
    不静默返回空结果；未知工具抛 :class:`ValueError`；工具本身报错抛
    :class:`MCPToolError`；超时（默认 30 秒，与 MCPServerConfig 同一口径）
    抛 :class:`asyncio.TimeoutError`。

    保险库（vault-bypass-claim）：arguments 带 vault_ref 时按
    agent_id（缺省 principal）+space_id claim 解析，未批抛
    MCPVaultError 暂停建审批、工具不执行；建 server 后 claim、
    call 前 finalize，call 前失败 release 不烧批准，call 后
    失败/超时 at-most-once complete；结果/错误返回前按注入
    明文脱敏；flag 关原样透传。
    """
    if not is_adapter_enabled():
        raise MCPDisabledError(
            "MCP 未启用：请先在环境变量里打开 JARVIS_MCP_ADAPTER_ENABLED=1"
            "（默认关闭；打开后只调内部只读工具）"
        )
    if arguments is not None and not isinstance(arguments, dict):
        raise ValueError("MCP 工具 arguments 必须是对象。")
    judged_timeout = mcp_timeout_or_none(timeout)
    if judged_timeout is None:
        raise ValueError("MCP 调用 timeout 必须是有限正秒数。")
    timeout = judged_timeout
    if tool_name not in MCP_INTERNAL_TOOLS:
        raise ValueError(
            f"内部 MCP 工具只开放 {list(MCP_INTERNAL_TOOLS)}，"
            f"不接受 {tool_name!r}（再加工具要先过技能分级与审批）"
        )
    vault_agent = agent_id or principal
    server = build_mcp_server(principal, status_fn)
    exec_arguments, secret_values, claim_ids = \
        _prepare_vault_arguments(
            arguments or {}, agent_id=vault_agent,
            space_id=space_id, tool_name=tool_name)
    finalized = False
    try:
        async with Client(server) as client:
            _finalize_vault_arguments(
                claim_ids, agent_id=vault_agent, space_id=space_id)
            finalized = True
            result = await asyncio.wait_for(
                client.call_tool(tool_name, exec_arguments),
                timeout=timeout
            )
    except BaseException as exc:
        # call 前失败（连接/finalize 复核）release 恢复批准；
        # finalize 后失败/超时/取消工具可能已执行，complete
        # at-most-once 不 release。MCPVaultError 已自带 release，
        # 重复 release 无副作用。
        if finalized:
            _complete_vault_arguments(claim_ids, agent_id=vault_agent)
        else:
            _release_vault_arguments(
                claim_ids, agent_id=vault_agent,
                reason="mcp_internal_call_not_started")
        if secret_values and isinstance(exc, Exception) \
                and not isinstance(exc, MCPVaultError) \
                and any(v and v in str(exc) for v in secret_values):
            # 异常文本回显注入明文：脱敏后以中性错误抛出，
            # 明文不进上层日志/聊天/审计。
            from ...ai.vault_runtime import scrub_secrets

            raise MCPToolError(
                scrub_secrets(str(exc), secret_values)) from None
        raise
    _complete_vault_arguments(claim_ids, agent_id=vault_agent)
    texts: List[str] = []
    for content in getattr(result, "content", None) or []:
        text = getattr(content, "text", None)
        if isinstance(text, str) and text:
            texts.append(text)
    joined = "\n".join(texts).strip()
    if secret_values:
        from ...ai.vault_runtime import scrub_secrets

        joined = scrub_secrets(joined, secret_values)
    if getattr(result, "is_error", False):
        raise MCPToolError(joined or f"MCP 工具 {tool_name} 返回错误")
    if not joined and getattr(result, "data", None) is not None:
        data = str(result.data)
        if secret_values:
            from ...ai.vault_runtime import scrub_secrets

            data = scrub_secrets(data, secret_values)
        return data
    return joined


def call_internal_tool_sync(
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
    principal: str = "",
    *,
    status_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    timeout: float = 30.0,
    agent_id: str = "",
    space_id: Optional[str] = None,
) -> str:
    """``call_internal_tool`` 的同步包装（测试 / 脚本入口用）。

    已有事件循环在跑时拒绝（不要在异步网关端点里调它，走 async 版）。
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(
            call_internal_tool(
                tool_name, arguments, principal,
                status_fn=status_fn, timeout=timeout,
                agent_id=agent_id, space_id=space_id,
            )
        )
    raise RuntimeError(
        "call_internal_tool_sync 不能在已有事件循环里调用，"
        "请改用 await call_internal_tool(...)"
    )
