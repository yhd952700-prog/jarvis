"""MCP server 配置存储（S3-3）：原子写 + 人话校验。

配置仍是既有 ``configs/mcp/servers.json``（``{"servers": [...]}``），不换格式。
路径可用 ``JARVIS_MCP_CONFIG_PATH`` 覆盖（测试/多实例用），默认仓库根下的
``configs/mcp/servers.json``。发现缓存 ``discovered.json`` 与配置同目录：
网关 discover 端点写入，聊天主循环只读它构建工具面（不在聊天热路径上联网）。

校验口径（坏配置给人话，不给堆栈）：
* name 必填、唯一，只允许字母/数字/``-``/``_``/``.``；
* transport 只认 ``stdio`` / ``http``；
* stdio 必须有 command 且过既有命令白名单（与适配层同一份名单）；
* http 必须有 http(s) url。
"""

from __future__ import annotations
from src.common.atomic_write import read_bounded_text

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from src._time import utc_now_iso_aware as _now
from src.common.mcp_value import (
    mcp_args_or_none, mcp_canonical_key, mcp_description_or_empty,
    mcp_identity_or_none, mcp_mapping_or_none, mcp_name_or_none,
    mcp_secret_key, mcp_secret_text, mcp_timeout_or_none,
    mcp_tool_name_or_none, mcp_transport_or_none, mcp_url_or_none,
)

CONFIG_ENV = "JARVIS_MCP_CONFIG_PATH"

#: 回显脱敏占位符。更新时原样回传该值 = 保留旧值（不把占位符写进配置/vault）。
REDACTED = "***"
#: env/headers 值写 ``vault:<ref>`` = 明文在 SecretStore，配置里只留引用。
VAULT_REF_PREFIX = "vault:"
# 敏感键名判定归 mcp_value.mcp_secret_key 唯一权威。


def _vault():
    """生产 vault = fail-closed SecretStore（与连接中心同一后端）。"""
    from src.security.secret_store import get_secret_store

    return get_secret_store()


def _is_secret_key(key: str) -> bool:
    # Shadow spellings judge the same key (bridge-check-c):
    # api<ZWSP>key / api key / fullwidth kept plaintext out of
    # the vault. Vocabulary lives in mcp_value sole authority.
    return mcp_secret_key(key)


def _vault_ref(text: str) -> Optional[str]:
    """Vault reference spelling: strip + case-insensitive prefix.

    `` vault:ref`` / ``VAULT:ref`` previously missed the prefix
    check and the literal was sent as the credential (or
    migrated into the vault as plaintext).
    """
    stripped = text.strip()
    if stripped[:len(VAULT_REF_PREFIX)].casefold() \
            == VAULT_REF_PREFIX:
        return stripped[len(VAULT_REF_PREFIX):].strip()
    return None


def _migrate_secrets(name: str, space_id: str, field: str,
                     mapping: Optional[Dict[str, Any]],
                     previous: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """敏感键明文 -> vault 引用。vault 不可用即人话拒绝，绝不明文落盘。

    与旧值相同的 legacy 明文不迁移也不报错：改绑/撤销分配是撤销
    路径，绝不能被保险库不可用卡住（旧明文已在盘上，迁移在下次
    改值时发生）。
    """
    if not mapping:
        return mapping
    out: Dict[str, Any] = {}
    for key, value in mapping.items():
        text = "" if value is None else str(value)
        # A secret-shaped value under an innocuous key
        # (``X-Custom: Bearer sk-...`` / ``FOO=sk-...``) is
        # still plaintext credential in servers.json
        # (mcp-check-e); key vocabulary alone missed it.
        if _vault_ref(text) is not None or not text or not (
                _is_secret_key(key) or mcp_secret_text(text)):
            out[key] = value
            continue
        if previous is not None and previous.get(key) == value:
            out[key] = value
            continue
        ref = f"mcp/{name}/{field}/{key}"
        try:
            _vault().set(ref, text,
                         ownership=({"space_id": space_id} if space_id else None))
        except Exception as exc:  # noqa: BLE001 - fail-closed 人话
            raise MCPConfigError(
                f"server「{name}」的 {field}.{key} 是敏感值，必须存保险库，"
                f"但保险库当前不可用（{exc}）。请先配置保险库主口令，"
                "或把该值改成 vault:<引用> 后重试；明文不会写进配置文件。"
            ) from exc
        out[key] = VAULT_REF_PREFIX + ref
    return out


def resolve_server_secrets(cfg: Dict[str, Any],
                           space_id: Optional[str] = None) -> Dict[str, Any]:
    """执行面解析 vault: 引用为明文（副本，配置本身不变）。

    解析范围 = server 绑定 Space（优先）或调用方 Space；引用不存在/
    跨 Space/保险库不可用一律抛 MCPConfigError（fail-closed，
    绝不把 ``vault:...`` 字面量当凭据发给外部 server）。
    """
    if type(cfg) is not dict:
        raise MCPConfigError("MCP server 配置形状不合法，已拒绝调用。")
    out = dict(cfg)
    eff = str(cfg.get("space_id") or "") or (space_id or "")
    for field in ("env", "headers"):
        mapping = cfg.get(field)
        if type(mapping) is not dict:
            continue
        resolved: Dict[str, Any] = {}
        for key, value in dict.items(mapping):
            text = value if type(value) is str else ""
            ref = _vault_ref(text)
            if ref is None:
                resolved[key] = value
                continue
            try:
                plain = _vault().get(ref, space_id=eff)
            except Exception as exc:  # noqa: BLE001
                raise MCPConfigError(
                    f"server「{cfg.get('name')}」的 {field}.{key} 保险库引用"
                    f"解析失败（{exc}），已拒绝调用。") from exc
            if plain is None:
                raise MCPConfigError(
                    f"server「{cfg.get('name')}」的 {field}.{key} 保险库引用"
                    "不存在或不在当前 Space，已拒绝调用（fail-closed）。")
            resolved[key] = plain
        out[field] = resolved
    return out


def redact_server(entry: Dict[str, Any]) -> Dict[str, Any]:
    """回显脱敏：env/headers 只留键名，值一律占位符（引用名也不回显）。

    Shadow field spellings (``env<ZWSP>`` / ``headers ``) redact
    too (bridge-check-c): hand-edited config echoed plaintext
    under a shadow key the exact-name check missed.
    """
    if type(entry) is not dict:
        return {}
    out = dict(entry)
    for field, mapping in dict.items(entry):
        if mcp_canonical_key(field) in ("env", "headers"):
            out[field] = {k: REDACTED for k in mapping} \
                if type(mapping) is dict else REDACTED
    # Url/args echo surface (mcp-check-e): a stock/hand-edited
    # config's secret query value or ``--api-key <secret>``
    # arg echoed verbatim while env/headers redacted.
    url = out.get("url")
    if type(url) is str and mcp_secret_text(url):
        from urllib.parse import urlsplit, urlunsplit

        try:
            parts = urlsplit(url)
            out["url"] = urlunsplit(
                (parts.scheme, parts.netloc, parts.path, "", ""))
        except ValueError:
            out["url"] = REDACTED
    args = out.get("args")
    if type(args) is list:
        cleaned = []
        redact_next = False
        for arg in args:
            if redact_next and type(arg) is str and arg:
                cleaned.append(REDACTED)
                redact_next = False
                continue
            redact_next = False
            if type(arg) is str and mcp_secret_text(arg):
                cleaned.append(REDACTED)
                continue
            cleaned.append(arg)
            if type(arg) is str:
                stripped = arg.lstrip("-")
                key, sep, _ = stripped.partition("=")
                if not sep:
                    key, sep, _ = stripped.partition(":")
                if sep and _is_secret_key(key):
                    cleaned[-1] = arg[:len(arg) - len(arg.split(sep, 1)[1])] \
                        + REDACTED
                elif not sep and _is_secret_key(stripped):
                    redact_next = True
        out["args"] = cleaned
    return out


def server_enabled(cfg: Dict[str, Any]) -> bool:
    """启用判定唯一口径：只有布尔 True 算启用。

    存量/手改配置里 enabled="false"、1、"yes" 等真值一律按停用
    处理（fail-closed），绝不让字符串 "false" 把停用变启用。
    """
    return isinstance(cfg, dict) and cfg.get("enabled") is True


def server_visible_to(cfg: Dict[str, Any], agent_id: str = "",
                      space_id: Optional[str] = None) -> bool:
    """授权主体判定（fail-closed）：谁能拿到这个 server 的工具。

    * Jarvis 本体/机主手动（agent_id 空或 ``jarvis``）：只认未绑定
      Space 的 server；绑了 Space 的 server 本体也不跨 Space 拿
      （跨 Space 例外须显式授权，不在此默认放行）。
    * 员工：必须在 visible_bots 名单内，且 server 绑了 Space 时
      员工实际 Space 必须一致。未绑定+名单空 = 员工一律拿不到
      （存量全局配置收敛为机主专用，分配后员工才可用）。
    """
    if not isinstance(cfg, dict):
        return False
    raw_space = cfg.get("space_id")
    if raw_space is not None and not isinstance(raw_space, str):
        return False
    # Canonical identity judgement (mcp-check-e): a fullwidth
    # spelling is the same visual identity the write face
    # stored judged (``ａｌｉｃｅ`` -> ``alice``), while a
    # namespace/reserved stock binding authorizes nobody.
    # Case stays exact -- ``ALICE`` is not ``alice``.
    bound_space = ""
    if raw_space:
        judged_space = mcp_identity_or_none(raw_space)
        if judged_space is None:
            return False
        bound_space = judged_space
    if agent_id is not None and not isinstance(agent_id, str):
        return False
    raw_agent = str(agent_id or "").strip()
    if not raw_agent or raw_agent == "jarvis":
        return not bound_space
    agent = mcp_identity_or_none(raw_agent)
    if agent is None:
        return False
    visible = cfg.get("visible_bots")
    # 畸形名单（字符串/非字符串元素）一律不授权：字符串逐字迭代
    # 会让员工 "b" 匹配 "bot1"，是 fail-open。
    if not isinstance(visible, (list, tuple)):
        return False
    judged_visible = [mcp_identity_or_none(v) for v in visible
                      if isinstance(v, str)]
    if agent not in judged_visible:
        return False
    if bound_space:
        judged_caller_space = mcp_identity_or_none(space_id) \
            if isinstance(space_id, str) else None
        if judged_caller_space != bound_space:
            return False
    return True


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


def _atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    from src.common.atomic_write import atomic_write_json

    atomic_write_json(path, payload, trailing_newline=True)


def _no_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def load_servers(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """读 server 列表；文件缺失=空配置（冷启不报错），坏 JSON 给人话错误。"""
    target = path or config_path()
    if not target.exists():
        return []
    try:
        # Duplicate keys last-write-won (mcp-check-e):
        # ``"enabled":false,"enabled":true`` silently enabled
        # a disabled server; refuse the file readably.
        data = json.loads(read_bounded_text(target),
                          object_pairs_hook=_no_duplicate_keys)
    except (OSError, ValueError) as exc:
        raise MCPConfigError(
            f"MCP 配置文件读不懂（{target}）：{exc}。请把文件改回合法 JSON 后重试，"
            "或删掉该文件回到空配置。"
        ) from exc
    if not isinstance(data, dict) or not isinstance(data.get("servers", []), list):
        raise MCPConfigError(
            f"MCP 配置文件格式不对（{target}）：根节点必须是对象且含 servers 数组。"
        )
    # 存量畸形条目收敛：无合法 name 的条目丢弃（否则 add 的
    # existing_names / 授权面 s["name"] 直接崩）；重复名首条为准，
    # 与 get_server 同一条——聊天面 dict 后写覆盖会让授权判定与
    # 执行复核看的不是同一条配置（Space/visible_bots 可被末条换掉）。
    out: List[Dict[str, Any]] = []
    seen: set = set()
    for entry in data.get("servers", [])[:512]:
        if type(entry) is not dict:
            continue
        name = mcp_name_or_none(entry.get("name"))
        # Case-shadow duplicates (``Alpha``/``ALPHA``) are one
        # server spelled twice; first row wins (mcp-check-e).
        if name is None or name.casefold() in seen:
            continue
        seen.add(name.casefold())
        clean = dict(entry)
        clean["name"] = name
        out.append(clean)
    return out


def _write_lock(target: Path):
    """跨进程写事务锁（portalocker 唯一权威）：读-改-写全程串行。

    原子写只保证单次写不撕裂；两网关进程并发 add/update/remove
    各自读旧全量再整份覆盖，后写者会吞掉先写者的改动（撤销
    停用/删 server 也可能被并发旧快照复活）。所有 RMW 面共用
    同一把 <文件>.lock。
    """
    from src.common.atomic_write import exclusive_file_lock

    return exclusive_file_lock(f"{target}.lock", description="MCP 配置")


def _save_servers_unlocked(servers: List[Dict[str, Any]], target: Path) -> None:
    _atomic_write_json(target, {"servers": list(servers)})


def save_servers(servers: List[Dict[str, Any]], path: Optional[Path] = None) -> None:
    target = path or config_path()
    with _write_lock(target):
        _save_servers_unlocked(servers, target)


def validate_server(raw: Dict[str, Any], *, existing_names: Optional[set] = None,
                    previous: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """校验并归一一条 server 配置；不合法抛 MCPConfigError（人话）。"""
    if not isinstance(raw, dict):
        raise MCPConfigError("server 配置必须是对象（含 name / transport 等字段）。")
    if not raw.get("name"):
        raise MCPConfigError("server 缺少 name：请给这个 MCP server 起一个唯一名字。")
    name = mcp_name_or_none(raw.get("name"))
    if name is None:
        raise MCPConfigError(
            "server 名字不合法：只允许字母、数字、-、_、.，且不超过 64 个字符。"
        )
    if existing_names and name.casefold() in {
            str(n).casefold() for n in existing_names}:
        raise MCPConfigError(f"已经有一个叫「{name}」的 MCP server 了，请换个名字或先删掉旧的。")
    transport = mcp_transport_or_none(raw.get("transport") or "stdio")
    if transport is None:
        raise MCPConfigError(
            f"server「{name}」的 transport 不支持：只支持 stdio（本地子进程）"
            "或 http（streamable HTTP）。"
        )
    enabled = raw.get("enabled", False)
    if not isinstance(enabled, bool):
        raise MCPConfigError(
            f"server「{name}」的 enabled 必须是布尔值 true/false，"
            "字符串等写法一律拒绝（防 \"false\" 被当启用）。")
    out: Dict[str, Any] = {
        "name": name,
        "transport": transport,
        "enabled": enabled,
        "timeout": 30.0,
    }
    timeout = mcp_timeout_or_none(raw.get("timeout", 30.0))
    if timeout is None:
        raise MCPConfigError(
            f"server「{name}」的 timeout 必须是大于 0、不超过 600 的秒数（如 30）。")
    out["timeout"] = timeout
    # 授权绑定（优先7）：space_id + visible_bots，与连接中心 visible_bots
    # 同口径。缺省空 = 未绑定（机主专用，员工拿不到，见 server_visible_to）。
    raw_space = raw.get("space_id")
    if raw_space is not None and not isinstance(raw_space, str):
        raise MCPConfigError(f"server「{name}」的 space_id 必须是字符串。")
    # Binding identities judged by mcp_value sole authority
    # (bridge-check-c): invisible/secret-shaped space/bot ids
    # were stored and echoed verbatim.
    space_id = ""
    if raw_space is not None and raw_space != "":
        judged_space = mcp_identity_or_none(raw_space)
        if judged_space is None:
            raise MCPConfigError(f"server「{name}」的 space_id 不合法。")
        space_id = judged_space
    visible_bots = raw.get("visible_bots") or []
    if type(visible_bots) is not list or len(visible_bots) > 1000:
        raise MCPConfigError(
            f"server「{name}」的 visible_bots 必须是员工 id 字符串数组。")
    judged_bots = [mcp_identity_or_none(v) for v in visible_bots]
    if any(v is None for v in judged_bots):
        raise MCPConfigError(
            f"server「{name}」的 visible_bots 必须是员工 id 字符串数组。")
    out["space_id"] = space_id
    # Case-shadow duplicates are one bot spelled twice
    # (mcp-check-e); first spelling keeps.
    seen_bots: set = set()
    deduped_bots = []
    for bot in judged_bots:
        if bot.casefold() not in seen_bots:
            seen_bots.add(bot.casefold())
            deduped_bots.append(bot)
    out["visible_bots"] = deduped_bots
    if transport == "stdio":
        if raw.get("command") is not None \
                and not isinstance(raw.get("command"), str):
            raise MCPConfigError(f"server「{name}」的 command 必须是字符串。")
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
                "可用环境变量 JARVIS_MCP_STDIO_ALLOWED_COMMANDS 调整）。"
            )
        args = mcp_args_or_none(raw.get("args") or [])
        if args is None:
            raise MCPConfigError(f"server「{name}」的 args 必须是字符串数组。")
        # 明文凭证拒：args 会原样落盘，--api-key=xxx / --api-key xxx /
        # --token:xxx 这类敏感赋值必须改走 env 的 vault:<引用>，
        # 绝不明文存进 servers.json。
        for index, arg in enumerate(args):
            # docker -e NAME 只传变量名不传值：裸环境变量名不是明文凭证
            # （值由执行面从保险库解析进环境）。
            if index > 0 and args[index - 1] in ("-e", "--env") \
                    and arg.replace("_", "").isalnum() \
                    and arg.upper() == arg and not arg[0].isdigit():
                continue
            stripped = arg.lstrip("-")
            key, sep, _ = stripped.partition("=")
            if not sep:
                key, sep, _ = stripped.partition(":")
            if sep and _is_secret_key(key):
                raise MCPConfigError(
                    f"server「{name}」的 args 里有明文敏感参数，"
                    "拒绝保存；请改放 env 并用 vault:<引用>。")
            if not sep and _is_secret_key(stripped) \
                    and index + 1 < len(args) and args[index + 1]:
                raise MCPConfigError(
                    f"server「{name}」的 args 里有明文敏感参数，"
                    "拒绝保存；请改放 env 并用 vault:<引用>。")
        env = raw.get("env")
        if env is not None:
            env = mcp_mapping_or_none(env)
            if env is None:
                raise MCPConfigError(
                    f"server「{name}」的 env 必须是字符串键值对对象。")
        out.update({"command": command, "args": list(args),
                    "env": _migrate_secrets(
                        name, space_id, "env", env,
                        previous=(previous or {}).get("env"))})
    else:
        if not raw.get("url"):
            raise MCPConfigError(f"server「{name}」是 http 传输但没填 url：请填 MCP endpoint 地址。")
        url = mcp_url_or_none(raw.get("url"))
        if url is None:
            raise MCPConfigError(
                f"server「{name}」的 url 不合法：必须是带主机的 http(s) 地址，"
                "且不嵌账号密码。")
        # 明文凭证拒：url 原样落盘且回显不脱敏，userinfo 与 query
        # 敏感参数（?token=…）一律拒，凭证改走 headers vault:<引用>。
        from urllib.parse import parse_qsl, urlsplit

        parts = urlsplit(url)
        if parts.username or parts.password:
            raise MCPConfigError(
                f"server「{name}」的 url 里嵌了账号密码，拒绝明文保存；"
                "请把凭证放 headers 并用 vault:<引用>。")
        if any(_is_secret_key(k) for k, _ in parse_qsl(parts.query)):
            raise MCPConfigError(
                f"server「{name}」的 url query 里有明文敏感参数，"
                "拒绝保存；请把凭证放 headers 并用 vault:<引用>。")
        if any(_is_secret_key(k)
               for k, _ in parse_qsl(parts.fragment)):
            raise MCPConfigError(
                f"server「{name}」的 url fragment 里有明文敏感参数，"
                "拒绝保存；请把凭证放 headers 并用 vault:<引用>。")
        auth = raw.get("auth")
        if auth not in (None, "", "oauth"):
            raise MCPConfigError(
                f"server「{name}」的 auth 只支持 oauth（或留空）；"
                "静态 token 请放 headers 并用 vault:<引用>，不明文保存。")
        headers = raw.get("headers")
        if headers is not None:
            headers = mcp_mapping_or_none(headers)
            if headers is None:
                raise MCPConfigError(
                    f"server「{name}」的 headers 必须是字符串键值对对象。")
        out.update({"url": url,
                    "headers": _migrate_secrets(
                        name, space_id, "headers", headers,
                        previous=(previous or {}).get("headers")),
                    "auth": auth or None})
    return out


def add_server(raw: Dict[str, Any], path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or config_path()
    with _write_lock(target):
        servers = load_servers(target)
        entry = validate_server(
            raw, existing_names={s["name"] for s in servers})
        servers.append(entry)
        _save_servers_unlocked(servers, target)
        return entry


def update_server(name: str, patch: Dict[str, Any], path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or config_path()
    with _write_lock(target):
        return _update_server_locked(name, patch, target)


def _update_server_locked(name: str, patch: Dict[str, Any],
                          target: Path) -> Dict[str, Any]:
    servers = load_servers(target)
    for i, s in enumerate(servers):
        if s.get("name") == name:
            merged = {**s, **patch, "name": name}
            # 回显脱敏占位符回传 = 保留旧值，绝不把 *** 写进配置/vault。
            for field in ("env", "headers"):
                new_map, old_map = merged.get(field), s.get(field)
                if isinstance(new_map, dict) and isinstance(old_map, dict):
                    merged[field] = {
                        k: (old_map[k] if v == REDACTED and k in old_map else v)
                        for k, v in new_map.items()}
            entry = validate_server(merged, existing_names=set(), previous=s)
            # 改绑 Space 同步 vault 引用归属，否则解析按新 Space
            # fail-closed 找不到旧归属条目。
            if str(entry.get("space_id") or "") != str(s.get("space_id") or ""):
                for field in ("env", "headers"):
                    for value in (entry.get(field) or {}).values():
                        text = value if type(value) is str else ""
                        ref = _vault_ref(text)
                        if ref is not None:
                            try:
                                _vault().set_ownership(
                                    ref,
                                    {"space_id": entry["space_id"]}
                                    if entry.get("space_id") else None)
                            except Exception as exc:  # noqa: BLE001
                                raise MCPConfigError(
                                    f"server「{name}」改绑 Space 时保险库"
                                    f"归属同步失败（{exc}），未保存。") from exc
            servers[i] = entry
            _save_servers_unlocked(servers, target)
            return entry
    raise MCPConfigError(f"没有叫「{name}」的 MCP server，无法修改。")


def set_enabled(name: str, enabled: bool, path: Optional[Path] = None) -> Dict[str, Any]:
    if not isinstance(enabled, bool):
        raise MCPConfigError("enabled 必须是布尔值 true/false。")
    # 启停不走 validate/迁移：停用是撤销路径，保险库不可用也必须能停。
    target = path or config_path()
    with _write_lock(target):
        servers = load_servers(target)
        for i, s in enumerate(servers):
            if s.get("name") == name:
                entry = {**s, "enabled": enabled}
                # 存量配置补齐绑定字段形状（值不变，仍是未绑定=机主专用）。
                entry.setdefault("space_id", "")
                entry.setdefault("visible_bots", [])
                servers[i] = entry
                _save_servers_unlocked(servers, target)
                return entry
    raise MCPConfigError(f"没有叫「{name}」的 MCP server，无法修改。")


def remove_server(name: str, path: Optional[Path] = None) -> bool:
    target = path or config_path()
    with _write_lock(target):
        servers = load_servers(target)
        kept = [s for s in servers if s.get("name") != name]
        if len(kept) == len(servers):
            return False
        _save_servers_unlocked(kept, target)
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
        data = json.loads(read_bounded_text(target),
                          object_pairs_hook=_no_duplicate_keys)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    # 畸形发现缓存收敛：条目须是对象、tools 须是对象数组、
    # manifest 须是对象；否则聊天/授权/列表面 t.get 直接崩，
    # 一条坏缓存拖垮整个 MCP 面。坏形状按"未发现"处理。
    out: Dict[str, Any] = {}
    for server, entry in list(data.items())[:512]:
        # Shadow server keys never match a real server and
        # unbounded tools/descriptions/manifests rode into the
        # chat/authorization surface whole (bridge-check-c).
        name = mcp_name_or_none(server)
        if name is None or type(entry) is not dict or any(
                name.casefold() == kept.casefold() for kept in out):
            continue
        clean = dict(entry)
        tools = entry.get("tools")
        cleaned_tools = []
        seen_tools: set = set()
        if type(tools) is list:
            for tool in tools[:512]:
                if type(tool) is not dict:
                    continue
                # Tool name judgement (mcp-check-e): secret /
                # giant / shadow-glyph names rode the cache
                # into the chat/authorization surface whole
                # while only the description was judged;
                # case-shadow duplicates keep the first.
                tool_name = mcp_tool_name_or_none(tool.get("name"))
                if tool_name is None or \
                        tool_name.casefold() in seen_tools:
                    continue
                seen_tools.add(tool_name.casefold())
                clean_tool = dict(tool)
                clean_tool["name"] = tool_name
                if "description" in clean_tool:
                    clean_tool["description"] = \
                        mcp_description_or_empty(
                            clean_tool.get("description"))
                cleaned_tools.append(clean_tool)
        clean["tools"] = cleaned_tools
        manifest = entry.get("manifest")
        if type(manifest) is not dict or len(json.dumps(
                manifest, ensure_ascii=False, default=str)) > 262144:
            clean.pop("manifest", None)
        out[name] = clean
    return out


def save_discovered(server: str, tools: List[Dict[str, Any]], manifest: Dict[str, Any],
                    path: Optional[Path] = None) -> None:
    if mcp_name_or_none(server) is None:
        raise MCPConfigError("发现缓存的 server 名不合法。")
    if not isinstance(tools, list) or len(tools) > 1000 or not all(
            isinstance(t, dict) for t in tools):
        raise MCPConfigError("发现缓存的 tools 必须是对象数组。")
    if not isinstance(manifest, dict):
        raise MCPConfigError("发现缓存的 manifest 必须是对象。")
    target = path or discovered_path()
    with _write_lock(target):
        data = load_discovered(target)
        data[server] = {"discovered_at": _now(), "tools": tools,
                        "manifest": manifest}
        _atomic_write_json(target, data)


def drop_discovered(server: str, path: Optional[Path] = None) -> None:
    target = path or discovered_path()
    with _write_lock(target):
        data = load_discovered(target)
        if server in data:
            del data[server]
            _atomic_write_json(target, data)
