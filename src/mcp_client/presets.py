"""MCP 预置服务目录（常用服务 6 卡）：后端唯一真源。

此前 6 卡只活在侧聊固定名 HTML 的前端硬编码里，integration 无此
目录——前端硬编码与后端注册面两套真相。本模块把目录收回后端：
前端工具页 MCP 面只消费 ``GET /v1/mcp/presets`` 单通道，添加走
``POST /v1/mcp/presets/{id}/install`` 落既有 store 注册面
（``configs/mcp/servers.json``），启停/发现/删除继续走既有
``/v1/mcp/servers/*``，不新建第二套注册表。

诚实状态口径（不冒充已连接）：
* ``not_added`` 未添加；``added_disabled`` 已添加未启用；
  ``enabled_undiscovered`` 已启用但尚未发现工具（未真连过）；
  ``connected`` 已启用且发现缓存有工具（真连通过的证据）。
* 需凭证的预置（GitHub）只登记 ``vault:<ref>`` 引用，绝不收
  明文、绝不回显明文；``credential_configured`` 只查保险库
  条目名清单（``list()``），不读明文值；保险库不可用时为
  ``None``（无法确认），不猜。
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from . import store

#: GitHub 预置的令牌引用：与 store 敏感键迁移同一命名
#: （``mcp/<server>/env/<KEY>``），机主在保险库按此名存令牌即可。
GITHUB_TOKEN_ENV = "GITHUB_PERSONAL_ACCESS_TOKEN"
GITHUB_TOKEN_REF = f"mcp/github/env/{GITHUB_TOKEN_ENV}"

PRESETS: List[Dict[str, Any]] = [
    {
        "id": "filesystem",
        "name": "filesystem",
        "title": "文件系统",
        "description": "读写本机文件，添加后可改命令里的目录。",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "memory",
        "name": "memory",
        "title": "记忆",
        "description": "跨对话长期记忆图谱。",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-memory"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "fetch",
        "name": "fetch",
        "title": "网页抓取",
        "description": "抓取网页内容给员工读。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "time",
        "name": "time",
        "title": "时间",
        "description": "各时区当前时间与换算。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-time"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "sequential-thinking",
        "name": "sequential-thinking",
        "title": "顺序思考",
        "description": "分步推理工具。",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-sequential-thinking"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "github",
        "name": "github",
        "title": "GitHub",
        "description": "仓库与议题；令牌走保险库，未配令牌不可用。",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-github"],
        # 只登记 vault 引用：明文令牌由机主存保险库同名条目，
        # 执行面 resolve_server_secrets 解析，配置/回显无明文。
        "env": {GITHUB_TOKEN_ENV: store.VAULT_REF_PREFIX + GITHUB_TOKEN_REF},
        "requires_credential": True,
        "credential_env": GITHUB_TOKEN_ENV,
        "credential_ref": GITHUB_TOKEN_REF,
    },
]

_BY_ID = {p["id"]: p for p in PRESETS}


def get_preset(preset_id: str) -> Optional[Dict[str, Any]]:
    return _BY_ID.get(str(preset_id or "").strip())


def _credential_refs() -> Optional[set]:
    """保险库条目名清单（不读明文）；不可用返回 None=无法确认。"""
    try:
        return set(store._vault().list())
    except Exception:  # noqa: BLE001 - 无法确认就如实标 None
        return None


def preset_status(preset: Dict[str, Any],
                  servers: List[Dict[str, Any]],
                  discovered: Dict[str, Any],
                  credential_refs: Optional[set]) -> Dict[str, Any]:
    """一条预置 + 真实注册/发现状态 → 前端消费形状（无明文）。"""
    entry = next((s for s in servers if s.get("name") == preset["name"]),
                 None)
    tools = [t.get("name") for t in
             ((discovered.get(preset["name"]) or {}).get("tools") or [])
             if isinstance(t, dict) and t.get("name")]
    if entry is None:
        status = "not_added"
    elif not entry.get("enabled"):
        status = "added_disabled"
    elif tools:
        status = "connected"
    else:
        status = "enabled_undiscovered"
    configured: Optional[bool] = None
    if preset["requires_credential"]:
        configured = (None if credential_refs is None
                      else preset["credential_ref"] in credential_refs)
    return {
        "id": preset["id"],
        "name": preset["name"],
        "title": preset["title"],
        "description": preset["description"],
        "transport": preset["transport"],
        "command_line": " ".join([preset["command"], *preset["args"]]),
        "status": status,
        "added": entry is not None,
        "enabled": bool(entry and entry.get("enabled")),
        "discovered_tools": tools,
        "requires_credential": bool(preset["requires_credential"]),
        "credential_env": preset["credential_env"],
        "credential_ref": preset["credential_ref"],
        "credential_configured": configured,
    }


def list_presets() -> List[Dict[str, Any]]:
    servers = store.load_servers()
    discovered = store.load_discovered()
    refs = _credential_refs()
    return [preset_status(p, servers, discovered, refs) for p in PRESETS]


def install_preset(preset_id: str) -> Dict[str, Any]:
    """把预置登记进既有 store（默认停用，启用是机主的下一步）。

    未知预置/重名抛 MCPConfigError（人话），网关映射 404/409。
    """
    preset = get_preset(preset_id)
    if preset is None:
        raise store.MCPConfigError(
            f"没有叫「{preset_id}」的预置服务，无法添加。")
    raw: Dict[str, Any] = {
        "name": preset["name"],
        "transport": preset["transport"],
        "command": preset["command"],
        "args": list(preset["args"]),
        "enabled": False,
    }
    if preset["env"]:
        raw["env"] = dict(preset["env"])
    entry = store.add_server(raw)
    return entry
