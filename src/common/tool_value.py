"""Tool shape judgement sole authority (tool-check 20261226).

Tool surfaces take shapes from model output, plugin/MCP listings and
caller code.  A wrong shape reading is fail-open in the worst places:
a permission checker returning ``"false"`` bool()-read as allowed, a
tool returning ``{"success": "false"}`` recorded as a successful
action, non-mapping inputs silently replaced with ``{}`` and the tool
executed anyway, and the registered ``Tool`` object staying a live
alias its holder can mutate (fn/permission) after approval.  This
module only judges shapes, fail-closed, delegating label/timeout/
single-line judgement to ``catalog_value``/``policy_value``:
containers are never str()-ified into repr identities, a bare string
is one entry, and only the true boolean ``True`` opens a gate.
Lifecycle/approval/permission policy stays with the registries.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Dict, List, Optional

from .catalog_value import registry_label_or_none, timeout_or_none
from .policy_value import single_line_text, str_entries, true_bool

MAX_LABEL = 200
MAX_DESCRIPTION = 4000
MAX_DEPENDENCIES = 64
MAX_SCHEMA_KEYS = 256
RISKS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
MAX_SCHEMA_NODES = 20000
MAX_SCHEMA_CHARS = 1_000_000


def _invisible(ch: str, body: bool = False) -> bool:
    # ZWNJ/ZWJ keep legitimate name use; body text keeps emoji
    # variation selectors. CGJ / bidi / noncharacters never ride.
    if ch in ("\u200c", "\u200d"):
        return False
    if body and "\ufe00" <= ch <= "\ufe0f":
        return False
    return unicodedata.category(ch) in (
        "Cf", "Cs", "Zl", "Zp") or ch == "\u034f" or (
        "\ufe00" <= ch <= "\ufe0f") or (
        "\U000e0100" <= ch <= "\U000e01ef") or (
        0xFDD0 <= ord(ch) <= 0xFDEF) or ord(ch) & 0xFFFE == 0xFFFE


def _secret(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # A secret split by spaces/NBSP still reads secret when the
    # adjacent tokens are joined (tool-check-d).
    tokens = text.split()
    for i in range(len(tokens)):
        joined = tokens[i]
        for j in range(i + 1, min(i + 4, len(tokens))):
            joined += tokens[j]
            if secret_shaped_text(joined):
                return True
    return False


def _canonical_key(value: Any) -> Optional[str]:
    """Canonical identity key: NFC, Zs folded, invisible dropped."""
    if type(value) is not str or len(value) > 1024:
        return None
    text = unicodedata.normalize("NFC", value)
    text = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text if not _invisible(ch))
    text = " ".join(text.split())
    return text or None


def tool_label_or_none(value: Any) -> Optional[str]:
    """Tool id/name/capability/permission shape or None (never repr).

    Registry-face judgement (ci38-chat): dotted ids
    (``jarvis.memory.search``) and capabilities
    (``system.status``) are registry names, not principals --
    the principal label judgement refused them all, so no
    built-in tool could register.  Principal/space/agent
    attribution faces keep ``label_or_none`` directly.
    """
    return registry_label_or_none(value, MAX_LABEL)


def tool_text_or_none(value: Any, cap: int = MAX_DESCRIPTION) -> Optional[str]:
    """Bounded description text or None; empty reads None.

    Exact str only (a subclass strip() fabricated text), garbage
    cap refuses instead of crashing/widening, raw length first,
    secret (incl. space-split) / bidi / noncharacter text refused,
    NFC canonical (tool-check-d). Emoji VS and newlines kept.
    """
    if type(cap) is not int or not 1 <= cap <= 100_000:
        return None
    if type(value) is not str or len(value) > cap + 1024:
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > cap:
        return None
    if any((ord(ch) < 32 and ch not in "\n\t")
           or _invisible(ch, body=True) for ch in text):
        return None
    if all(unicodedata.category(ch).startswith("M")
           or ch in ("\u200c", "\u200d") or ch.isspace()
           for ch in text):
        return None
    if _secret(text):
        return None
    return text


def tool_risk_or_none(value: Any) -> Optional[str]:
    """Risk vocabulary LOW/MEDIUM/HIGH/CRITICAL or None.

    Exact str only; a recognisable shadow spelling (ZWSP /
    fullwidth / NBSP padding) reads its true risk instead of
    dropping a HIGH tool to a garbage reading (tool-check-d).
    """
    if type(value) is not str or len(value) > 64:
        return None
    text = unicodedata.normalize("NFKC", value)
    text = "".join(ch for ch in text if not _invisible(ch))
    text = " ".join(
        "".join(" " if unicodedata.category(ch) == "Zs" else ch
                for ch in text).split()).upper()
    return text if text in RISKS else None


def tool_timeout_or_none(value: Any) -> Optional[float]:
    """Timeout seconds: true finite number in (0, 600] or None."""
    return timeout_or_none(value, low=1e-9, high=600.0)


def tool_dependencies_or_none(value: Any) -> Optional[List[str]]:
    """Dependency labels: bounded list of labels or None.

    A bare string is shape garbage here, never its characters;
    ``None`` reads the empty list (the dataclass default shape).
    """
    if value is None:
        return []
    if type(value) not in (list, tuple) or len(value) > MAX_DEPENDENCIES:
        return None
    out: List[str] = []
    for item in value:
        label = tool_label_or_none(item)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def tool_sensitive_key_or_none(value: Any) -> Optional[str]:
    """Canonical sensitive input key name or None (tool-check-d).

    Shadow spellings (ZWSP/NBSP/NFD) are one key, so a sensitive
    list entry still matches the shadow input key it names.
    """
    return _canonical_key(value)


def tool_sensitive_keys(value: Any) -> List[str]:
    """Sensitive input key names; a bare string is one key.

    Canonical, deduplicated, bounded; giant keys dropped.
    """
    out: List[str] = []
    for entry in str_entries(value):
        key = _canonical_key(entry)
        if key is not None and key not in out:
            out.append(key)
        if len(out) >= 256:
            break
    return out


def tool_gate_true(value: Any) -> bool:
    """Gate verdict: only true boolean True opens (``"false"`` no)."""
    return true_bool(value)


def tool_reported_failure(output: Any) -> bool:
    """In-band tool verdict: explicit False/0/``"false"`` is failure.

    Only a mapping carrying a ``success`` key can report; a missing
    key keeps the historical success reading, but a present garbage
    verdict never bool()-reads as success. Evil dict hooks never
    run (dict.items bypass) and shadow/capital success keys still
    report, any non-True duplicate failing closed (tool-check-d).
    """
    if not isinstance(output, dict):
        return False
    for key, verdict in dict.items(output):
        canonical = _canonical_key(key)
        if canonical is not None and canonical.casefold() == "success":
            if verdict is not True:
                return True
    return False


def tool_schema_copy(value: Any) -> Optional[Dict[str, Any]]:
    """Deep-copied bounded JSON-like schema mapping or None.

    ``None`` reads the empty schema; a non-mapping, non-string keys,
    cycles or unbounded nesting read None (caller refuses) instead
    of riding into validation/audit as a repr or a crash. Exact
    types only (evil hooks never run), secret/invisible keys and
    values refused, canonical duplicate keys refused, -0.0
    normalised, and total nodes/chars budgeted so a shared DAG
    cannot expand unbounded (tool-check-d).
    """
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_SCHEMA_KEYS:
        return None
    seen = set()
    budget = [MAX_SCHEMA_NODES, MAX_SCHEMA_CHARS]

    def spend(nodes: int = 1, chars: int = 0) -> None:
        budget[0] -= nodes
        budget[1] -= chars
        if budget[0] < 0 or budget[1] < 0:
            raise ValueError("schema budget")

    def copy(item: Any, depth: int) -> Any:
        spend()
        if depth > 8:
            raise ValueError("schema too deep")
        if item is None or type(item) is bool:
            return item
        if type(item) is int:
            if abs(item) > 10 ** 18:
                raise ValueError("schema int too large")
            return item
        if type(item) is float:
            if not math.isfinite(item):
                raise ValueError("schema float not finite")
            return item + 0.0 if item == 0 else item
        if type(item) is str:
            if len(item) > 8192:
                raise ValueError("schema string too long")
            spend(chars=len(item))
            text = unicodedata.normalize("NFC", item)
            if any(_invisible(ch, body=True) for ch in text) \
                    or _secret(text):
                raise ValueError("schema string shape")
            return text
        if type(item) in (list, tuple):
            if id(item) in seen or len(item) > 1000:
                raise ValueError("schema cycle/too large")
            seen.add(id(item))
            try:
                return [copy(v, depth + 1) for v in item]
            finally:
                seen.discard(id(item))
        if type(item) is dict:
            if id(item) in seen or len(item) > MAX_SCHEMA_KEYS:
                raise ValueError("schema cycle/too large")
            seen.add(id(item))
            try:
                out = {}
                for key, val in item.items():
                    if type(key) is not str or len(key) > 256:
                        raise ValueError("schema key shape")
                    spend(chars=len(key))
                    canonical = _canonical_key(key)
                    if canonical is None or _secret(canonical):
                        raise ValueError("schema key shape")
                    if canonical in out:
                        raise ValueError("schema duplicate key")
                    out[canonical] = copy(val, depth + 1)
                return out
            finally:
                seen.discard(id(item))
        raise ValueError("schema value shape")

    try:
        return copy(value, 0)
    except (ValueError, RecursionError):
        return None


def tool_audit_text(value: Any, cap: int = 200) -> str:
    """Bounded single-line audit/error text (never repr, no forging)."""
    return single_line_text(value, cap)


def tool_top_k_or_none(value: Any) -> Optional[int]:
    """Selection count: true int in [0, 100] or None."""
    if type(value) is not int:
        return None
    return value if 0 <= value <= 100 else None


# --- tool-check-b: dual tool judgement contract shapes ---
# Residual: seven tool adapters (datetime/deep_research/file/
# media/plugin/research/builtin_wrapper) echoed container reprs
# (secrets) into envelope/errors, crashed unhashable method /
# bare params / non-mapping response or outcome, and let secret
# params ride. Delegates failure_value, no second copy.

def judged_tool_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_tool_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_tool_params(value: Any) -> Optional[Dict[str, Any]]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def tool_error_parts(error: Any, fallback: str) -> Dict[str, Any]:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        # Fallback is judged too: a secret/container fallback never
        # rides the envelope (tool-check-d).
        parts["message"] = tool_text_or_none(fallback, 512) \
            or "tool core refused"
    return parts


# --- AgentScope audit (2026-12-29) ------------------------------------
# Design learned from agentscope-ai/agentscope (Apache-2.0, Copyright
# 2024 Alibaba): a ReAct loop with batched sequential/concurrent tool
# acting.  Judgement only; no code copied.  Jarvis previously had no
# batch-mode authority, so nothing judged when parallel tool calls
# were safe.  Concurrent only when every call is an exact-spelling
# read with no in-batch dependency; any write/external effect or
# dependency forces sequential; garbage refuses instead of guessing.
# Its permission bypass mode is NOT learned: approval stays on.

_TOOL_BATCH_EFFECTS = ("read", "write", "external")
_TOOL_BATCH_MAX = 16


def judged_tool_batch_mode(calls: Any) -> Optional[str]:
    """Judge a tool-call batch: "concurrent", "sequential" or None."""
    if type(calls) is not list or not 1 <= len(calls) <= _TOOL_BATCH_MAX:
        return None
    names = []
    for call in calls:
        if type(call) is not dict or set(call) != {
                "name", "effect", "depends_on"}:
            return None
        name, effect, deps = call["name"], call["effect"], \
            call["depends_on"]
        if type(name) is not str or not name or len(name) > 128 \
                or name != name.strip() or name in names:
            return None
        if type(effect) is not str or effect not in _TOOL_BATCH_EFFECTS:
            return None
        if type(deps) is not list or len(deps) > _TOOL_BATCH_MAX \
                or any(type(d) is not str or not d for d in deps) \
                or len(set(deps)) != len(deps):
            return None
        names.append(name)
    sequential = False
    for call in calls:
        if call["effect"] != "read":
            sequential = True
        for dep in call["depends_on"]:
            if dep == call["name"] or dep not in names:
                return None
            sequential = True
    return "sequential" if sequential else "concurrent"
