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

from src.common.principal_names import (RESERVED_SPACE_IDS,
                                        RESERVED_SPACE_PREFIXES)

import hashlib
import json
import math
import unicodedata
from typing import Any, Dict, Optional

from .catalog_value import label_or_none
from .mcp_value import (
    mcp_description_or_empty, mcp_name_or_none, mcp_secret_text,
    mcp_tool_name_or_none, mcp_unsafe_text,
)
from .policy_value import safe_attr as _safe_attr
from .policy_value import JSON_COMPACT_SEPARATORS

MAX_DEPTH = 16
MAX_NODES = 4096
MAX_TEXT = 65536
# Aggregate text budget (rpc-check-b): the node budget alone let
# 4096 strings of 64k ride as a 256MB argument/result/schema.
# 262144 aligns the mcp write-call arguments byte cap.
MAX_TOTAL_TEXT = 262144
MAX_FINGERPRINT_TEXT = 1048576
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
    if value is None or (type(value) is str and value == ""):
        return ""
    clean = label_or_none(value, MAX_IDENTITY)
    if clean is None:
        return None
    # Reserved spellings (rpc-check-b, human/feature shape):
    # principal:/role:/global_legacy/__unassigned__ posed as an
    # agent/Space identity on the execution attribution path.
    squashed = unicodedata.normalize(
        "NFKC", clean).replace(" ", "").casefold()
    if squashed in RESERVED_SPACE_IDS \
            or squashed.startswith(RESERVED_SPACE_PREFIXES):
        return None
    return clean


def _json_safe(value: Any, depth: int, budget: list,
               *, refuse_secret: bool = False) -> Any:
    # Exact types only (bridge-check-c): evil str/dict/list
    # subclasses ran __len__/items/iter hooks inside judgement.
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        return _BAD
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) < 2 ** 63 else _BAD
    if type(value) is float:
        if not math.isfinite(value):
            return _BAD
        return 0.0 if value == 0 else value
    if type(value) is str:
        if len(value) > MAX_TEXT:
            return _BAD
        budget[1] -= len(value)
        # Surrogate/noncharacter/bidi text refused (rpc-check-b):
        # a surrogate env value crashed fingerprint encoding, and
        # invisible text rode arguments/results verbatim. Emoji
        # variation selectors keep their legitimate use.
        if budget[1] < 0 or mcp_unsafe_text(
                value, multiline=True, allow_variation=True):
            return _BAD
        if refuse_secret and mcp_secret_text(value):
            return _BAD
        return value
    if type(value) in (list, tuple):
        if len(value) > MAX_NODES:
            return _BAD
        out = []
        for item in value:
            clean = _json_safe(item, depth + 1, budget,
                               refuse_secret=refuse_secret)
            if clean is _BAD:
                return _BAD
            out.append(clean)
        return out
    if type(value) is dict:
        if len(value) > MAX_NODES:
            return _BAD
        out = {}
        canonical_keys = set()
        for key, item in dict.items(value):
            if type(key) is not str or len(key) > MAX_IDENTITY \
                    or mcp_unsafe_text(key):
                return _BAD
            # Canonical duplicate keys (rpc-check-b, mcp-check-d
            # shape): NFD/NFC and NBSP/space spellings are one
            # argument spelled twice; the executor must not see a
            # shadow second value the approver never saw.
            canonical = " ".join(
                "".join(" " if unicodedata.category(ch) == "Zs"
                        else ch for ch in unicodedata.normalize(
                            "NFC", key)).split())
            if canonical in canonical_keys:
                return _BAD
            canonical_keys.add(canonical)
            budget[1] -= len(key)
            if budget[1] < 0:
                return _BAD
            if refuse_secret and mcp_secret_text(key):
                return _BAD
            clean = _json_safe(item, depth + 1, budget,
                               refuse_secret=refuse_secret)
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
    if type(value) is not dict:
        return None
    clean = _json_safe(value, 0, [MAX_NODES, MAX_TOTAL_TEXT])
    return clean if type(clean) is dict else None


def rpc_fingerprint(server_cfg: Any) -> Optional[str]:
    """Session fingerprint: sha256 of judged config fields.

    Resolved secrets (env/headers/auth) decide session identity
    without being kept in plaintext in the adapter cache; a
    garbage field refuses instead of repr-colliding two configs
    into one session.
    """
    if type(server_cfg) is not dict:
        return None
    fields = {}
    for key in _FINGERPRINT_FIELDS:
        value = dict.get(server_cfg, key)
        if value is None:
            fields[key] = None
            continue
        clean = _json_safe(
            value, 0, [MAX_NODES, MAX_FINGERPRINT_TEXT])
        if clean is _BAD:
            return None
        fields[key] = clean
    canonical = json.dumps(
        fields, ensure_ascii=False, sort_keys=True,
        separators=JSON_COMPACT_SEPARATORS)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _result_secret_text(text: str) -> bool:
    """Secret judgement for tool result text.

    A vault_ref entry_id is an identifier, not credential material,
    yet its 32-hex shape alone reads secret-shaped and dropped the
    whole flag-off passthrough result. Judge a copy with that one
    identifier blanked; any other secret shape still refuses.
    """
    if not mcp_secret_text(text):
        return False
    # True means secret-shaped (fail-closed refusal), not success.
    try:  # nosemgrep: jarvis-swallow-exception-return-success
        payload = json.loads(text)
    except (ValueError, RecursionError):
        return True
    if type(payload) is not dict:
        return True
    ref = payload.get("vault_ref")
    if type(ref) is not dict or type(ref.get("entry_id")) is not str:
        return True
    payload = dict(payload)
    payload["vault_ref"] = dict(ref, entry_id="entry")
    return mcp_secret_text(json.dumps(payload, ensure_ascii=False))


def rpc_result_text(result: Any, tool_name: Any) -> str:
    """External result -> bounded true text for the model.

    Non-text content items drop instead of crashing the join or
    repr-riding; only the true boolean ``True`` reads as error;
    structured content must be bounded JSON-safe or it reads as
    no content, never a str() dump.
    """
    tool = rpc_tool_name(tool_name) or "tool"
    content = _safe_attr(result, "content")
    texts = []
    total = 0
    if type(content) in (list, tuple):
        for item in content[:MAX_CONTENT_ITEMS]:
            text = _safe_attr(item, "text")
            # Exact str + secret refusal (bridge-check-c): an
            # external server returning a credential (or split
            # spelling) rode verbatim to the model/logs, and an
            # evil str subclass crashed the join via __len__.
            if type(text) is not str or not text \
                    or mcp_unsafe_text(
                        text, multiline=True, allow_variation=True) \
                    or _result_secret_text(text):
                continue
            total += len(text)
            if total > MAX_TEXT:
                texts.append(text[:MAX_TEXT - (total - len(text))])
                break
            texts.append(text)
    joined = "\n".join(texts).strip()
    if _safe_attr(result, "is_error") is True:
        return f"MCP 工具 {tool} 返回错误：{joined or '（无内容）'}"
    if joined:
        return joined
    structured = _safe_attr(result, "structured_content")
    if structured is not None:
        clean = _json_safe(structured, 0,
                           [MAX_NODES, MAX_TOTAL_TEXT],
                           refuse_secret=True)
        if clean is not _BAD:
            return json.dumps(clean, ensure_ascii=False)
    return "（工具没有返回内容）"


def rpc_discovered_tool(tool: Any) -> Optional[Dict[str, Any]]:
    """One tools/list entry -> bounded JSON-safe dict or None.

    Garbage annotations/schema refuse the whole tool
    (rpc-check-b): replacing them with empty defaults hid a
    destructiveHint / locator parameter and classified the
    tool read. Both schema spellings present must agree --
    a benign ``input_schema`` must not hide a locator
    ``inputSchema`` (mcp-check-d shape at discovery time).
    """
    name = rpc_tool_name(_safe_attr(tool, "name"))
    if name is None:
        return None
    description = mcp_description_or_empty(
        _safe_attr(tool, "description"))
    annotations = _safe_attr(tool, "annotations")
    if annotations is not None and type(annotations) is not dict:
        dump = _safe_attr(annotations, "model_dump")
        if not callable(dump):
            return None
        try:
            annotations = dump()
        except Exception:  # noqa: BLE001 - external shape
            return None
    if annotations is None:
        clean_annotations: Dict[str, Any] = {}
    elif type(annotations) is dict:
        judged = _json_safe(
            annotations, 0, [MAX_NODES, MAX_TOTAL_TEXT],
            refuse_secret=True)
        if type(judged) is not dict:
            return None
        clean_annotations = judged
    else:
        return None
    schemas = []
    for field in ("input_schema", "inputSchema"):
        schema = _safe_attr(tool, field)
        if schema is None:
            continue
        if type(schema) is not dict:
            return None
        judged = _json_safe(
            schema, 0, [MAX_NODES, MAX_TOTAL_TEXT],
            refuse_secret=True)
        if type(judged) is not dict:
            return None
        schemas.append(judged)
    if len(schemas) == 2 and schemas[0] != schemas[1]:
        return None
    return {
        "name": name,
        "description": description,
        "inputSchema": schemas[0] if schemas
        else {"type": "object", "properties": {}},
        "annotations": clean_annotations,
    }
