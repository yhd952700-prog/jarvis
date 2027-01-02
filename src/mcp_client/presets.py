"""MCP 预置服务目录（常用服务 16 卡）：后端唯一真源。

此前 6 卡只活在侧聊固定名 HTML 的前端硬编码里，integration 无此
目录——前端硬编码与后端注册面两套真相。本模块把目录收回后端：
前端工具页 MCP 面只消费 ``GET /v1/mcp/presets`` 单通道，添加走
``POST /v1/mcp/presets/{id}/install`` 落既有 store 注册面
（``configs/mcp/servers.json``），启停/发现/删除继续走既有
``/v1/mcp/servers/*``，不新建第二套注册表。

状态判定唯一权威在 TS 核心 ``sidecar/src/mcp-preset.ts``
（dual120 A，IPC ``mcp.presets``，global_legacy 信封）：本模块只
提取 typed facts（同名匹配/启用真值/工具 dict 与名在位/凭证引用
成员/目录 id 匹配布尔）并本地回填目录文案与工具名，目录文案、
服务器名、工具名、凭证引用原文不进 IPC；核心不可用 fail-closed，
不编造状态。诚实状态口径（不冒充已连接）：
* ``not_added`` 未添加；``added_disabled`` 已添加未启用；
  ``enabled_undiscovered`` 已启用但尚未发现工具（未真连过）；
  ``connected`` 已启用且发现缓存有工具（真连通过的证据）。
* 需凭证的预置（GitHub）只登记 ``vault:<ref>`` 引用，绝不收
  明文、绝不回显明文；``credential_configured`` 只查保险库
  条目名清单（``list()``），不读明文值；保险库不可用时为
  ``None``（无法确认），不猜。
"""

from __future__ import annotations

from typing import Any, Dict, List

from src.common.chrome_devtools_mcp import PRESET_ARGS as _CDT_ARGS
from src.common.github_mcp_status import PRESET_ARGS as _GH_ARGS
from src.common.preset_value import (
    discovered_tool_name_or_none,
    mcp_preset_or_none,
    preset_id_for_message,
    preset_id_or_none,
)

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
        "id": "git",
        "name": "git",
        "title": "Git 仓库",
        "description": "读本机 Git 仓库状态与历史（官方 MCP git server，MIT）。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-git"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "github",
        "name": "github",
        "title": "GitHub",
        "description": "GitHub 官方 MCP（MIT，钉版 2.4.2 digest）；"
                       "本机 Docker 运行、默认只读，令牌走保险库，"
                       "未装 Docker/未配令牌不可用；添加后默认停用。",
        "transport": "stdio",
        "command": "docker",
        # 钉版+只读参数唯一权威 src.common.github_mcp_status；
        # -e 只传变量名，令牌值由执行面从保险库解析，不进参数。
        "args": list(_GH_ARGS),
        # 只登记 vault 引用：明文令牌由机主存保险库同名条目，
        # 执行面 resolve_server_secrets 解析，配置/回显无明文。
        "env": {GITHUB_TOKEN_ENV: store.VAULT_REF_PREFIX + GITHUB_TOKEN_REF},
        "requires_credential": True,
        "credential_env": GITHUB_TOKEN_ENV,
        "credential_ref": GITHUB_TOKEN_REF,
    },
    {
        "id": "playwright",
        "name": "playwright",
        "title": "浏览器操作",
        "description": "微软官方 Playwright MCP（Apache-2.0），驱动本机浏览器；添加后默认停用。",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@playwright/mcp@latest"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "chrome-devtools",
        "name": "chrome-devtools",
        "title": "Chrome 调试",
        "description": "Google 官方 Chrome DevTools MCP（BSD-3，"
                       "钉版 1.17.0），查页面控制台/网络/性能；"
                       "默认关用量统计/CrUX/JS 求值/file 导航，"
                       "网络头脱敏、隔离 profile；添加后默认停用。",
        "transport": "stdio",
        "command": "npx",
        # 钉版+硬化参数唯一权威 src.common.chrome_devtools_mcp。
        "args": list(_CDT_ARGS),
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "markitdown",
        "name": "markitdown",
        "title": "文档转 Markdown",
        "description": "微软 MarkItDown MCP（MIT），本机把 PDF/Word/Excel/PPT 转 Markdown；添加后默认停用。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["markitdown-mcp"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "excel",
        "name": "excel",
        "title": "Excel 表格",
        "description": "社区 Excel MCP（MIT），本机建/读/改 Excel 图表公式透视表；添加后默认停用，可改命令加 --allow-dir 限目录。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["excel-mcp-server", "stdio", "--allow-dir", "."],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "duckduckgo",
        "name": "duckduckgo",
        "title": "免费搜索",
        "description": "社区 DuckDuckGo MCP（MIT），无账号无 Key 本机搜索读页；添加后默认停用。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["duckduckgo-mcp-server"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "arxiv",
        "name": "arxiv",
        "title": "arXiv 论文",
        "description": "社区 arXiv MCP（Apache-2.0），本机搜/下/读论文；添加后默认停用。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["arxiv-mcp-server"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "wikipedia",
        "name": "wikipedia",
        "title": "维基百科",
        "description": "社区 Wikipedia MCP（MIT），无账号无 Key 查维基条目；添加后默认停用。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["wikipedia-mcp"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        "id": "calculator",
        "name": "calculator",
        "title": "计算器",
        "description": "社区 Calculator MCP（MIT），本机精确数值计算；添加后默认停用。",
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-calculator"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
    {
        # cc-switch (farion1231/cc-switch, MIT) mcpPresets.ts
        # 五预设中 Jarvis 原缺的唯一一卡，形态照上游适配。
        "id": "context7",
        "name": "context7",
        "title": "Context7 文档检索",
        "description": "查开源库最新官方文档与代码示例"
        "（@upstash/context7-mcp，MIT）；添加后默认停用，"
        "启用后联网查文档。",
        "transport": "stdio",
        "command": "npx",
        # Pinned to src.common.context7_status.PRESET_ARGS
        # (batch 11: unpinned preset was the gap).
        "args": ["-y", "@upstash/context7-mcp@4.9.22"],
        "env": None,
        "requires_credential": False,
        "credential_env": "",
        "credential_ref": "",
    },
]

_BY_ID = {p["id"]: p for p in PRESETS}


def _judge(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine import mcp_preset as contract

    return contract.judge(method, contract.GLOBAL_SPACE, params)


def get_preset(preset_id: str) -> dict[str, Any] | None:
    # preset-check: judged id (container reads unknown, never
    # str()-ified) and a judged COPY -- the live catalog dict is
    # never handed out for one caller to poison every install.
    judged = preset_id_or_none(preset_id)
    if judged is None:
        return None
    plan = _judge("get", {"id_match": [key == judged for key in _BY_ID]})
    index = plan["index"]
    if index < 0:
        return None
    return mcp_preset_or_none(list(_BY_ID.values())[index])


def _credential_refs() -> set | None:
    """保险库条目名清单（不读明文）；不可用返回 None=无法确认。"""
    try:
        return set(store._vault().list())
    except Exception:  # noqa: BLE001 - 无法确认就如实标 None
        return None


def _status_facts(preset: dict[str, Any],
                  servers: list[dict[str, Any]],
                  discovered: dict[str, Any],
                  credential_refs: set | None):
    """提取 typed facts（判定归 TS 核心）；回填材料留本地。"""
    # preset-check: stored/caller shapes judged here -- garbage
    # rows are skipped, never crash the whole catalog, and a
    # garbage discovered shape reads no tools (not connected).
    # preset-check-e: exact containers only (evil dict/list/set
    # hooks fabricated match/enabled/credential/tools), bounded
    # scans (200k discovered tools burned ~24s of label
    # judgement; facts collect the judged cap), and a shadow
    # server name is the same server, not a second one.
    from itertools import islice

    from src.common.catalog_value import label_or_none

    if type(servers) not in (list, tuple):
        servers = []
    if type(discovered) is not dict:
        discovered = {}
    if credential_refs is not None and type(credential_refs) not in (
            set, frozenset, list, tuple):
        credential_refs = None
    server_match = []
    server_enabled = []
    for server in islice(servers, 10_000):
        if type(server) is not dict:
            continue
        name = dict.get(server, "name")
        matched = type(name) is str and label_or_none(
            name, 128) == preset["name"]
        if matched:
            # Legacy next() short-circuit: entries after the
            # first same-name match were never touched; the
            # compacted facts keep the TS outcome identical.
            server_match.append(True)
            server_enabled.append(
                dict.get(server, "enabled") is True)
            break
        if len(server_match) < 512:
            server_match.append(False)
            server_enabled.append(
                dict.get(server, "enabled") is True)
    entry = dict.get(discovered, preset["name"])
    tools_value = dict.get(entry, "tools") \
        if type(entry) is dict else None
    tools_raw = []
    tool_facts = []
    if type(tools_value) in (list, tuple):
        for tool in islice(tools_value, 10_000):
            if len(tool_facts) >= 512:
                break
            # Only judged tools collect (garbage prefix must
            # not hide real tools behind the cap); refill
            # indices stay aligned with the collected rows.
            if type(tool) is dict and \
                    discovered_tool_name_or_none(tool) is not None:
                tools_raw.append(tool)
                tool_facts.append({
                    "is_dict": True, "name_present": True})
    requires_raw = preset["requires_credential"]
    credential_member = False
    if requires_raw and credential_refs is not None:
        ref = preset["credential_ref"]
        credential_member = any(
            type(item) is str and item == ref
            for item in islice(credential_refs, 10_000))
    refill = {
        "id": preset["id"],
        "name": preset["name"],
        "title": preset["title"],
        "description": preset["description"],
        "transport": preset["transport"],
        "command": preset["command"],
        "args": [*preset["args"]],
        "credential_env": preset["credential_env"],
        "credential_ref": preset["credential_ref"],
        "tools_raw": tools_raw,
    }
    facts = {
        "server_match": server_match,
        "server_enabled": server_enabled,
        "tools": tool_facts,
        "requires_credential": bool(requires_raw),
        "credential_refs_present": credential_refs is not None,
        "credential_member": bool(credential_member),
        "arg_count": len(refill["args"]),
    }
    return facts, refill


def _refill_status(plan: dict[str, Any],
                   refill: dict[str, Any]) -> dict[str, Any]:
    parts = [refill["command"], *refill["args"]]
    return {
        "id": refill["id"],
        "name": refill["name"],
        "title": refill["title"],
        "description": refill["description"],
        "transport": refill["transport"],
        "command_line": " ".join(parts[i] for i in plan["part_indices"]),
        "status": plan["status"],
        "added": plan["added"],
        "enabled": plan["enabled"],
        "discovered_tools": [
            discovered_tool_name_or_none(refill["tools_raw"][i])
            for i in plan["tool_indices"]],
        "requires_credential": plan["requires_credential"],
        "credential_env": refill["credential_env"],
        "credential_ref": refill["credential_ref"],
        "credential_configured": plan["credential_configured"],
    }


def preset_status(preset: dict[str, Any],
                  servers: list[dict[str, Any]],
                  discovered: dict[str, Any],
                  credential_refs: set | None) -> dict[str, Any]:
    """一条预置 + 真实注册/发现状态 → 前端消费形状（无明文）。

    四态优先级/工具筛选/凭证三态判定归 TS 核心
    （sidecar/src/mcp-preset.ts）；此处只提取 facts 并回填。
    """
    judged = mcp_preset_or_none(preset)
    if judged is None:
        raise ValueError("mcp preset shape is invalid")
    facts, refill = _status_facts(judged, servers, discovered,
                                  credential_refs)
    return _refill_status(_judge("status", facts), refill)


def list_presets() -> list[dict[str, Any]]:
    servers = store.load_servers()
    discovered = store.load_discovered()
    refs = _credential_refs()
    judged = [mcp_preset_or_none(p) for p in PRESETS]
    if any(p is None for p in judged):
        raise ValueError("mcp preset catalog shape is invalid")
    extracted = [_status_facts(p, servers, discovered, refs)
                 for p in judged]
    plan = _judge("list", {"presets": [facts for facts, _ in extracted]})
    return [_refill_status(item_plan, refill)
            for item_plan, (_, refill) in zip(plan["plans"], extracted, strict=True)]


def install_preset(preset_id: str) -> dict[str, Any]:
    """把预置登记进既有 store（默认停用，启用是机主的下一步）。

    未知预置/重名抛 MCPConfigError（人话），网关映射 404/409。
    env 在位才登记的判定归 TS 核心。
    """
    preset = get_preset(preset_id)
    if preset is None:
        raise store.MCPConfigError(
            f"没有叫「{preset_id_for_message(preset_id)}」"
            "的预置服务，无法添加。")
    raw: dict[str, Any] = {
        "name": preset["name"],
        "transport": preset["transport"],
        "command": preset["command"],
        "args": list(preset["args"]),
        "enabled": False,
    }
    env = preset["env"]
    if _judge("install", {"env_present": bool(env)})["include_env"]:
        raw["env"] = dict(env)
    entry = store.add_server(raw)
    return entry
