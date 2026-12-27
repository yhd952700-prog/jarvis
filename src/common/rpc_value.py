"""RPC remote-call shape judgement sole authority (rpc-check 20261227).

The MCP client bridge is Jarvis's generic remote-call surface:
owner config, model-supplied arguments and external servers'
results all cross it. Before this module the bridge str()-ified
container server names into repr lock/cache identities, handed
garbage tool names/arguments/agent ids straight to the adapter,
kept resolved vault secrets in plaintext inside the session
fingerprint string, and crashed joining non-text result content
(or repr-ified structured content back to the model). This
module only judges shapes, fail-closed, delegating name/tool
judgement to ``mcp_value``: containers never become identities,
arguments must be bounded JSON-safe, fingerprints are hashes,
and result text is bounded true text. Authorization stays with
the store/bridge approval gates.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Dict, Optional

from .catalog_value import label_or_none
from .mcp_value import mcp_name_or_none, mcp_tool_name_or_none

MAX_DEPTH = 16
MAX_NODES = 4096
MAX_TEXT = 65536
MAX_CONTENT_ITEMS = 128
MAX_IDENTITY = 200
_FINGERPRINT_FIELDS = (
    "command", "args", "env", "transport", "url", "headers",
    "auth", "timeout",
)


def rpc_server_name(value: Any) -> Optional[str]:
    """Server identity: judged MCP name or None (never repr)."""
    return mcp_name_or_none(value)


def rpc_tool_name(value: Any) -> Optional[str]:
    """Tool identity: judged MCP tool name or None."""
    return mcp_tool_name_or_none(value)


def rpc_identity_or_none(value: Any) -> Optional[str]:
    """Agent/space identity: bounded single-line text or None.

    ``None``/empty read as the empty identity only where the
    caller documents it; containers never ride as repr.
    """
    if value is None or value == "":
        return ""
    return label_or_none(value, MAX_IDENTITY)


def _json_safe(value: Any, depth: int, budget: list) -> Any:
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        return _BAD
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if abs(value) < 2 ** 63 else _BAD
    if isinstance(value, float):
        return value if math.isfinite(value) else _BAD
    if isinstance(value, str):
        return value if len(value) <= MAX_TEXT else _BAD
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            clean = _json_safe(item, depth + 1, budget)
            if clean is _BAD:
                return _BAD
            out.append(clean)
        return out
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str) or len(key) > MAX_IDENTITY:
                return _BAD
            clean = _json_safe(item, depth + 1, budget)
            if clean is _BAD:
                return _BAD
            out[key] = clean
        return out
    return _BAD


class _Bad:
    pass


_BAD = _Bad()


def rpc_arguments_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Call arguments: bounded JSON-safe mapping or None.

    NaN/inf, sets, container keys and deep/huge payloads refuse
    whole; the caller never forwards a half-judged argument set
    to an external server.
    """
    if not isinstance(value, dict):
        return None
    clean = _json_safe(value, 0, [MAX_NODES])
    return clean if isinstance(clean, dict) else None


def rpc_fingerprint(server_cfg: Any) -> Optional[str]:
    """Session fingerprint: sha256 of judged config fields.

    Resolved secrets (env/headers/auth) decide session identity
    without being kept in plaintext in the adapter cache; a
    garbage field refuses instead of repr-colliding two configs
    into one session.
    """
    if not isinstance(server_cfg, dict):
        return None
    fields = {}
    for key in _FINGERPRINT_FIELDS:
        value = server_cfg.get(key)
        if value is None:
            fields[key] = None
            continue
        clean = _json_safe(value, 0, [MAX_NODES])
        if clean is _BAD:
            return None
        fields[key] = clean
    canonical = json.dumps(
        fields, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def rpc_result_text(result: Any, tool_name: Any) -> str:
    """External result -> bounded true text for the model.

    Non-text content items drop instead of crashing the join or
    repr-riding; only the true boolean ``True`` reads as error;
    structured content must be bounded JSON-safe or it reads as
    no content, never a str() dump.
    """
    tool = rpc_tool_name(tool_name) or "tool"
    content = getattr(result, "content", None)
    texts = []
    total = 0
    if isinstance(content, (list, tuple)):
        for item in content[:MAX_CONTENT_ITEMS]:
            text = getattr(item, "text", None)
            if not isinstance(text, str) or not text:
                continue
            total += len(text)
            if total > MAX_TEXT:
                texts.append(text[:MAX_TEXT - (total - len(text))])
                break
            texts.append(text)
    joined = "\n".join(texts).strip()
    if getattr(result, "is_error", False) is True:
        return f"MCP 工具 {tool} 返回错误：{joined or '（无内容）'}"
    if joined:
        return joined
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        clean = _json_safe(structured, 0, [MAX_NODES])
        if clean is not _BAD:
            return json.dumps(clean, ensure_ascii=False)
    return "（工具没有返回内容）"


def rpc_discovered_tool(tool: Any) -> Optional[Dict[str, Any]]:
    """One tools/list entry -> bounded JSON-safe dict or None."""
    name = rpc_tool_name(getattr(tool, "name", None))
    if name is None:
        return None
    description = getattr(tool, "description", None)
    if not isinstance(description, str):
        description = ""
    annotations = getattr(tool, "annotations", None)
    if hasattr(annotations, "model_dump"):
        try:
            annotations = annotations.model_dump()
        except Exception:
            annotations = {}
    clean_annotations = _json_safe(annotations, 0, [MAX_NODES]) \
        if isinstance(annotations, dict) else _BAD
    schema = getattr(tool, "input_schema", None) \
        or getattr(tool, "inputSchema", None)
    clean_schema = _json_safe(schema, 0, [MAX_NODES]) \
        if isinstance(schema, dict) else _BAD
    return {
        "name": name,
        "description": description[:MAX_TEXT],
        "inputSchema": clean_schema if isinstance(clean_schema, dict)
        else {"type": "object", "properties": {}},
        "annotations": clean_annotations
        if isinstance(clean_annotations, dict) else {},
    }
