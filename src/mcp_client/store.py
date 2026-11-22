"""MCP server 配置存储（S3-3）：原子写 + 人话校验。

配置仍是既有 ``configs/mcp/servers.json``（``{"servers": [...]}``），不换格式。
路径可用 ``LIUHAO_MCP_CONFIG_PATH`` 覆盖（测试/多实例用），默认仓库根下的
``configs/mcp/servers.json``。发现缓存 ``discovered.json`` 与配置同目录：
网关 discover 端点写入，聊天主循环只读它构建工具面（不在聊天热路径上联网）。

校验口径（坏配置给人话，不给堆栈）：
* name 必填、唯一，只允许字母/数字/``-``/``_``/``.``；
* transport 只认 ``stdio`` / ``http``；
* stdio 必须有 command 且过既有命令白名单（与适配层同一份名单）；
* http 必须有 http(s) url。
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

CONFIG_ENV = "LIUHAO_MCP_CONFIG_PATH"
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}$")


class MCPConfigError(ValueError):
    """配置不合法。消息面向机主，必须能直接展示。"""


def config_path() -> Path:
    raw = (os.environ.get(CONFIG_ENV) or "").strip()
    if raw:
        return Path(raw)
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / "configs" / "mcp" / "servers.json"


def discovered_path() -> Path:
    return config_path().with_name("discovered.json")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    fd, tmp = tempfile.mkstemp(prefix=".mcp-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def load_servers(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """读 server 列表；文件缺失=空配置（冷启不报错），坏 JSON 给人话错误。"""
    target = path or config_path()
    if not target.exists():
        return []
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MCPConfigError(
            f"MCP 配置文件读不懂（{target}）：{exc}。请把文件改回合法 JSON 后重试，"
            "或删掉该文件回到空配置。"
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("servers", []), list):
        raise MCPConfigError(
            f"MCP 配置文件格式不对（{target}）：根节点必须是对象且含 servers 数组。"
        )
    return [dict(s) for s in data.get("servers", []) if isinstance(s, dict)]


def save_servers(servers: List[Dict[str, Any]], path: Optional[Path] = None) -> None:
    _atomic_write_json(path or config_path(), {"servers": list(servers)})


def validate_server(raw: Dict[str, Any], *, existing_names: Optional[set] = None) -> Dict[str, Any]:
    """校验并归一一条 server 配置；不合法抛 MCPConfigError（人话）。"""
    if not isinstance(raw, dict):
        raise MCPConfigError("server 配置必须是对象（含 name / transport 等字段）。")
    name = str(raw.get("name") or "").strip()
    if not name:
        raise MCPConfigError("server 缺少 name：请给这个 MCP server 起一个唯一名字。")
    if not _NAME_RE.match(name):
        raise MCPConfigError(
            f"server 名字「{name}」不合法：只允许字母、数字、-、_、.，且不超过 64 个字符。"
        )
    if existing_names and name in existing_names:
        raise MCPConfigError(f"已经有一个叫「{name}」的 MCP server 了，请换个名字或先删掉旧的。")
    transport = str(raw.get("transport") or "stdio").strip().lower()
    if transport in ("streamable-http", "streamable_http"):
        transport = "http"
    if transport not in ("stdio", "http"):
        raise MCPConfigError(
            f"server「{name}」的 transport「{transport}」不支持：只支持 stdio（本地子进程）"
            "或 http（streamable HTTP）。"
        )
    out: Dict[str, Any] = {
        "name": name,
        "transport": transport,
        "enabled": bool(raw.get("enabled", False)),
        "timeout": 30.0,
    }
    try:
        timeout = float(raw.get("timeout", 30.0))
    except (TypeError, ValueError):
        raise MCPConfigError(f"server「{name}」的 timeout 不是数字，请填秒数（如 30）。") from None
    if timeout <= 0 or timeout > 600:
        raise MCPConfigError(f"server「{name}」的 timeout 必须在 1–600 秒之间。")
    out["timeout"] = timeout
    if transport == "stdio":
        command = str(raw.get("command") or "").strip()
        if not command:
            raise MCPConfigError(
                f"server「{name}」是 stdio 传输但没填 command：请填启动命令（如 python3）。"
            )
        # 与适配层同一份白名单，避免网关放行、连接时才被拒的两套口径。
        from src.adapters.mcp.mcp_adapter import _command_basename, _stdio_allowlist

        if _command_basename(command) not in _stdio_allowlist():
            raise MCPConfigError(
                f"server「{name}」的命令「{_command_basename(command)}」不在允许名单内"
                "（只允许 python/python3/node/npx/uv/uvx/docker 等解释器与包运行器；"
                "可用环境变量 LIUHAO_MCP_STDIO_ALLOWED_COMMANDS 调整）。"
            )
        args = raw.get("args") or []
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            raise MCPConfigError(f"server「{name}」的 args 必须是字符串数组。")
        env = raw.get("env")
        if env is not None and not isinstance(env, dict):
            raise MCPConfigError(f"server「{name}」的 env 必须是对象（键值对）。")
        out.update({"command": command, "args": list(args), "env": env})
    else:
        url = str(raw.get("url") or "").strip()
        if not url:
            raise MCPConfigError(f"server「{name}」是 http 传输但没填 url：请填 MCP endpoint 地址。")
        if not (url.startswith("http://") or url.startswith("https://")):
            raise MCPConfigError(f"server「{name}」的 url 必须以 http:// 或 https:// 开头。")
        headers = raw.get("headers")
        if headers is not None and not isinstance(headers, dict):
            raise MCPConfigError(f"server「{name}」的 headers 必须是对象（键值对）。")
        out.update({"url": url, "headers": headers, "auth": raw.get("auth")})
    return out


def add_server(raw: Dict[str, Any], path: Optional[Path] = None) -> Dict[str, Any]:
    servers = load_servers(path)
    entry = validate_server(raw, existing_names={s["name"] for s in servers})
    servers.append(entry)
    save_servers(servers, path)
    return entry


def update_server(name: str, patch: Dict[str, Any], path: Optional[Path] = None) -> Dict[str, Any]:
    servers = load_servers(path)
    for i, s in enumerate(servers):
        if s.get("name") == name:
            merged = {**s, **patch, "name": name}
            entry = validate_server(merged, existing_names=set())
            servers[i] = entry
            save_servers(servers, path)
            return entry
    raise MCPConfigError(f"没有叫「{name}」的 MCP server，无法修改。")


def set_enabled(name: str, enabled: bool, path: Optional[Path] = None) -> Dict[str, Any]:
    return update_server(name, {"enabled": bool(enabled)}, path)


def remove_server(name: str, path: Optional[Path] = None) -> bool:
    servers = load_servers(path)
    kept = [s for s in servers if s.get("name") != name]
    if len(kept) == len(servers):
        return False
    save_servers(kept, path)
    return True


def get_server(name: str, path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    for s in load_servers(path):
        if s.get("name") == name:
            return s
    return None


# ------------------------------------------------------------ 发现缓存
def load_discovered(path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or discovered_path()
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_discovered(server: str, tools: List[Dict[str, Any]], manifest: Dict[str, Any],
                    path: Optional[Path] = None) -> None:
    target = path or discovered_path()
    data = load_discovered(target)
    data[server] = {"discovered_at": _now(), "tools": tools, "manifest": manifest}
    _atomic_write_json(target, data)


def drop_discovered(server: str, path: Optional[Path] = None) -> None:
    target = path or discovered_path()
    data = load_discovered(target)
    if server in data:
        del data[server]
        _atomic_write_json(target, data)
