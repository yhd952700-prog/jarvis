"""事件形状判定唯一权威（event-check 2026-12-27）。

探针实证的残留缺陷：history limit 0/负数返回全量、垃圾
max_history 崩或无界；容器归属以 repr 骑行 space 身份、容器
type 崩 is_approval、裸串 metadata/tags 崩；``approval_authority
="false"`` 真值放行审批事件、``active="false"`` 照投递、垃圾
scope 崩 matches；publish 非 Event/容器 type 半路崩留部分状态；
cursor 收 ``+5``/Unicode 数字、pin 容器 key repr 且无界、retry
浮点下标崩；信封 priority 容器崩、correlation 容器骑行、NaN
载荷照收；网关空主体归属全真、容器 sub/scope 以 repr 上屏。

本模块只判形状：垃圾读无信号/拒绝，绝不证明归属、绝不放行
审批、绝不把容器 repr 写进事件/前端。
"""
from __future__ import annotations
from src.common.policy_value import clamped_int, int_in_range_or_default
from src.common.policy_value import JSON_COMPACT_SEPARATORS

from datetime import datetime, timezone
from typing import Any, Optional
from src.common.policy_value import index_or_none as _index_or_none
dead_letter_index = _index_or_none
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
judged_event_space = _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_event_method = _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_event_params = _failure_params_judged
from src.common.failure_value import fallback_error_parts as _fallback_error_parts
event_error_parts = _fallback_error_parts
from src.common.policy_value import true_bool as _true_bool

MAX_LABEL = 512
MAX_ID = 256
MAX_TAGS = 64
MAX_HISTORY = 100000
DEFAULT_HISTORY = 10000
MAX_PINNED = 1024
DEFAULT_DEAD_LETTERS = 1000
MAX_DEAD_LETTERS = 10000
MAX_CURSOR_SEQ = 9007199254740991
SCOPES = ("L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7")
PRIORITIES = ("low", "normal", "high", "critical")

__all__ = [
    "DEFAULT_DEAD_LETTERS", "DEFAULT_HISTORY", "MAX_CURSOR_SEQ",
    "MAX_DEAD_LETTERS", "MAX_HISTORY", "MAX_ID",
    "MAX_LABEL", "MAX_PINNED", "MAX_TAGS", "PRIORITIES", "SCOPES",
    "attribution_id", "counter_or_zero", "cursor_seq", "event_label",
    "history_limit", "max_dead_letters_or_default",
    "dead_letter_attempt", "dead_letter_index",
    "max_history_or_default", "metadata_or_empty", "only_true",
    "pin_key", "priority_or_normal", "scope_or_closed",
    "subscription_scope", "tags_or_empty", "timestamp_or_none",
    "event_error_parts", "judged_event_method",
    "judged_event_params", "judged_event_space",
    "bounded_event_payload", "frame_event_name",
    "judged_signal_envelope", "MAX_SIGNAL_PAYLOAD_BYTES",
    "summary_text_or_empty",
]


_EVENT_LABEL_CACHE: dict = {}
_ATTRIBUTION_CACHE: dict = {}


def event_label(raw: Any, max_len: int = MAX_LABEL,
                descriptive: bool = False) -> Optional[str]:
    # Success-only memo (ci40266): pure judgement, hot paths
    # re-judge the same labels thousands of times (audit
    # attribution per append). Only passed labels are retained
    # (never refused/secret-shaped text), bounded exact-str keys.
    if type(raw) is str and len(raw) <= 256 \
            and type(max_len) is int and type(descriptive) is bool:
        key = (raw, max_len, descriptive)
        hit = _EVENT_LABEL_CACHE.get(key)
        if hit is not None:
            return hit
        result = _event_label_uncached(raw, max_len, descriptive)
        if result is not None:
            if len(_EVENT_LABEL_CACHE) >= 8192:
                _EVENT_LABEL_CACHE.clear()
            _EVENT_LABEL_CACHE[key] = result
        return result
    return _event_label_uncached(raw, max_len, descriptive)


def _event_label_uncached(raw: Any, max_len: int = MAX_LABEL,
                          descriptive: bool = False) -> Optional[str]:
    """Canonical event label, delegating usage identity judgement.

    event-check-e: fullwidth/NBSP spellings were second event/
    source/space identities beside the canonical one, bidi/zero-
    width fillers, pure punctuation, homoglyph, reserved and
    separator-split-secret spellings rode in, and evil str hooks
    crashed.  One identity via usage_label_or_none; cafe/star/
    dotted types keep.

    event-check-i: entity/legacy-entity/encoded/injection-
    separator/edge spellings (``alice&ampbob``/``alice;bob``/
    ``%61lice``/``.alice``) posed beside the bare identity in
    type/source/attribution/pin/frame/envelope faces.  Shape
    and edge judgement delegate to the principal authority,
    named entities to the grant authority; descriptive text
    (metadata values) is not an identity and keeps its
    punctuation.
    """
    if type(raw) is str and raw.strip() in ("*", "\uff0a"):
        return "*"  # subscription wildcard, canonical one spelling
    from src.common.usage_value import usage_label_or_none
    label = usage_label_or_none(raw, max_len)
    if not label:
        return None
    if descriptive is not True:
        from src.common.grant_value import _named_entity_shadow
        from src.common.principal_names import (
            identity_edge_refused, identity_shape_refused)
        if identity_shape_refused(label) \
                or identity_edge_refused(label) \
                or _named_entity_shadow(label) \
                or any(ch in label for ch in ";|<>?#,"):
            return None
    return label


def attribution_id(raw: Any) -> Optional[str]:
    """归属 ID：真文本/真 int 有界，容器/bool 读无归属。"""
    if type(raw) is str and len(raw) <= 256:
        hit = _ATTRIBUTION_CACHE.get(raw)
        if hit is not None:
            return hit
        result = _attribution_id_uncached(raw)
        if result is not None:
            if len(_ATTRIBUTION_CACHE) >= 8192:
                _ATTRIBUTION_CACHE.clear()
            _ATTRIBUTION_CACHE[raw] = result
        return result
    return _attribution_id_uncached(raw)


def _attribution_id_uncached(raw: Any) -> Optional[str]:
    if type(raw) is int:
        if abs(raw) > 10 ** 18:
            return None
        raw = str(raw)
    if type(raw) is str and raw.casefold().startswith("human:"):
        raw = raw[6:]
    # Canonical UUID is a machine-generated id, not a principal
    # spelling: principal_or_none refused ~0.5% of uuid4 values
    # (leet-shaped hex segments), silently dropping those
    # correlation chains (ci53068395721 defect test). Exact
    # 8-4-4-4-12 hex only; every other shape keeps full judgement.
    if type(raw) is str and len(raw) == 36 and raw[8] == raw[13] \
            == raw[18] == raw[23] == "-" and all(
                ch in "0123456789abcdefABCDEF"
                for i, ch in enumerate(raw) if i not in (8, 13, 18, 23)):
        return raw
    label = event_label(raw, MAX_ID)
    if label is None or "%" in label or "::" in label \
            or label.startswith(":") or label.endswith(":") \
            or ":$" in label or label.casefold().endswith(":ads"):
        return None
    # event-check-f: namespace/Windows/slash spellings were a
    # second attribution identity beside the bare one; identity
    # judgement delegates principal_names (human:alice -> alice).
    from src.common.principal_names import principal_or_none
    return principal_or_none(label)


def _enum_spelling(raw: Any) -> Optional[str]:
    """Exact str / real Enum value only; evil .value hooks never run.

    Shadow spellings (fullwidth/case) read the true enum word --
    a fullwidth L0 used to read closed L7 and HIGH read normal.
    """
    from enum import Enum
    if isinstance(raw, Enum):
        try:
            raw = raw.value
        except Exception:
            return None
    if type(raw) is str:
        # event-check-i: encoded shadow vocabulary read the
        # wrong word (``h&#105;gh`` read normal, ``&#76;0``
        # read closed L7); decoding delegates to the protocol
        # authority, the decoded spelling is the true word.
        from src.common.protocol_value import decoded_identity_text
        raw = decoded_identity_text(raw)
    label = event_label(raw, 32)
    return label


def scope_or_closed(raw: Any) -> str:
    """事件 scope：合法枚举/影子拼写读真值，垃圾读 L7（最严）。"""
    label = _enum_spelling(raw)
    value = label.upper() if label else None
    return value if value in SCOPES else "L7"


def subscription_scope(raw: Any) -> str:
    """订阅 scope：合法/影子拼写读真值，垃圾读 L0（最严，少收）。"""
    label = _enum_spelling(raw)
    value = label.upper() if label else None
    return value if value in SCOPES else "L0"


def priority_or_normal(raw: Any) -> str:
    label = _enum_spelling(raw)
    value = label.lower() if label else None
    return value if value in PRIORITIES else "normal"


_SENSITIVE_KEYS = frozenset({
    "apikey", "secret", "token", "password", "passwd", "pwd",
    "credential", "credentials", "authorization", "auth", "key",
    "privatekey", "accesstoken", "refreshtoken", "cvv", "cvc",
    "signature", "signingkey", "encryptionkey", "masterkey",
    "recoverycode", "backupcode", "csrf", "sessionid", "cookie",
    # event-check-i: synonyms/numbered spellings rode metadata
    # and payload verbatim beside the judged names.
    "jwt", "dsn", "databaseurl", "connectionstring", "accesskey",
    "authcode", "verificationcode", "onetimecode",
    # Guard-check-d: reset/magic/invite/activation/license
    # spellings rode the error echo beside the judged names.
    "resetcode", "magiclink", "invitecode", "activationcode",
    "license", "licensekey",
})


def _sensitive_key(name: str) -> bool:
    squashed = "".join(
        ch for ch in name.casefold() if ch.isalnum())
    if squashed in _SENSITIVE_KEYS:
        return True
    # Numbered variants (apikey2/password2/api_key_0) are the
    # same secret field; token_count/country_code keep.
    return squashed.rstrip("0123456789") in _SENSITIVE_KEYS \
        and squashed[-1:].isdigit()


def _split_secret(text: str) -> bool:
    import re
    return bool(re.search(
        r"(?i)(?:s[.\-_/]k|gh[poprs][.\-_/]|sk[.\-_/])"
        r"[-A-Za-z0-9_]{8,}", text))


_FILLER_GLYPHS = frozenset(
    "\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _secret_text(text: str) -> bool:
    """Plain/split/encoded/unicode-hyphen secret is one secret.

    event-check-i: ``%73k-...`` and ``sk<U+2010>...`` rode
    payload and summary verbatim; decoding delegates to the
    protocol authority, shape to the session authority.
    """
    from src.common.protocol_value import decoded_identity_text
    from src.common.session_value import secret_shaped_text
    for variant in (text, decoded_identity_text(text)):
        folded = "".join(
            "-" if ch in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
            else ch for ch in variant)
        if _split_secret(folded) or secret_shaped_text(folded):
            return True
    return False


def metadata_or_empty(raw: Any) -> dict:
    """Judged metadata: canonical keys, no shadow-sensitive or
    duplicate-canonical keys, no split-secret string values.

    event-check-e: a fullwidth api_key rode beside api_key and
    canonical duplicates silently overwrote.  Bounded scan.
    """
    if type(raw) is not dict:
        return {}
    out: dict = {}
    conflicts: set = set()
    # event-check-i: only the first MAX_TAGS raw rows were
    # scanned (materialised whole), so a garbage/sensitive
    # prefix hid every real entry.  Bounded scan collects up
    # to MAX_TAGS judged entries; garbage does not eat the cap.
    from itertools import islice
    for key, value in islice(raw.items(), 10000):
        if len(out) >= MAX_TAGS:
            break
        name = event_label(key, MAX_ID)
        if name is None:
            continue
        if _sensitive_key(name):
            continue
        if type(value) is str and value.strip() and (
                event_label(value, 4096, descriptive=True) is None
                or _secret_text(value)):
            continue
        folded = name.casefold()
        if folded in out:
            conflicts.add(folded)
            continue
        # Nested containers judged too: a secret key one level
        # down rode verbatim before (event-check-f).
        out[folded] = (name, bounded_event_payload(value)
                       if type(value) in (dict, list, tuple)
                       else value)
    for folded in conflicts:
        out.pop(folded, None)
    return {name: value for name, value in out.values()}


def tags_or_empty(raw: Any) -> set:
    """tags 只收真标签集合/序列，裸串绝不逐字拆。"""
    from src.common.tag_value import tags_or_empty as _judged
    return set(_judged(raw, cap=MAX_TAGS, chars=MAX_ID,
                       containers=(set, list, tuple, frozenset)))


def timestamp_or_none(raw: Any) -> Optional[datetime]:
    """真 datetime 归一 naive UTC（与 utc_now 口径一致）。"""
    if type(raw) is not datetime or raw.year > 2100:
        return None
    if raw.tzinfo is not None:
        try:
            return raw.astimezone(timezone.utc).replace(
                tzinfo=None)
        except Exception:  # broken tzinfo hooks too (a27)
            return None  # year 0001 +offset, UTC out of range (a26)
    return raw


def history_limit(raw: Any) -> int:
    """history limit：真 int 钳 [0, MAX_HISTORY]，垃圾读 0 不全量。"""
    from src.common.policy_value import clamped_int
    return clamped_int(raw, 0, 0, MAX_HISTORY)


def max_history_or_default(raw: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(raw, DEFAULT_HISTORY, 1, MAX_HISTORY)


def cursor_seq(stream_id: Any, raw: Any) -> Optional[int]:
    """`<stream>:<seq>` 游标：seq 只认 ASCII 数字有界。"""
    value = raw[0] if type(raw) in (list, tuple) and raw else raw
    stream = event_label(stream_id, MAX_ID)
    if stream is None or type(value) is not str or not value \
            or len(value) > MAX_LABEL:
        return None
    parts = value.split(":")
    if len(parts) != 2 or event_label(parts[0], MAX_ID) != stream:
        return None
    digits = parts[1]
    if not digits or len(digits) > 16 or not all(
            "0" <= c <= "9" for c in digits):
        return None
    # event-check-i: leading-zero seq was a second cursor
    # spelling beside the canonical one.
    if len(digits) > 1 and digits[0] == "0":
        return None
    parsed = int(digits)
    return parsed if parsed <= MAX_CURSOR_SEQ else None


def pin_key(raw: Any) -> Optional[str]:
    """pin key: canonical segments (NUL separator kept).

    event-check-e: fullwidth segments were a second pin beside
    the canonical one; filler segments refuse.
    """
    if type(raw) is not str or not raw or len(raw) > MAX_LABEL:
        return None
    parts = [event_label(part, MAX_ID) for part in raw.split(chr(0))]
    if any(part is None for part in parts):
        return None
    return chr(0).join(parts)


def counter_or_zero(raw: Any) -> int:
    """计数器（seq/evicted）：真 int 非负有界，垃圾读 0 不骑行。"""
    return clamped_int(raw, 0, 0, MAX_CURSOR_SEQ)


def max_dead_letters_or_default(raw: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(raw, DEFAULT_DEAD_LETTERS, 1, MAX_DEAD_LETTERS)


MAX_DEAD_LETTER_ATTEMPT = 1000000


def dead_letter_attempt(raw: Any) -> int:
    """死信 attempt：真 int 有界，垃圾/假值串读 1 不骑行。"""
    return int_in_range_or_default(raw, 1, MAX_DEAD_LETTER_ATTEMPT, 1)


# --- event-check-c: dual event-json-safe contract shapes ---
# Residual: adapter envelope/build/unwrap/transport/sidecar echoed
# container reprs (secrets), crashed unhashable method / bare
# params / non-mapping response or outcome. Delegates failure_value.


only_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)


# --- event-check-d: gateway projection residual ---
# Probe: summary text rode secret/unbounded, payload projection
# traversed deep/cyclic/huge/evil shapes per node (hang/crash/
# repr), tampered type could forge SSE frames, signal kind
# unbounded. Shape/bounds here; representation stays TS core,
# secret masking delegates audit projection_redact/redact_text.
MAX_PAYLOAD_DEPTH = 6
MAX_PAYLOAD_ITEMS = 50
MAX_PAYLOAD_NODES = 200
MAX_PAYLOAD_TEXT = 2000
MAX_SUMMARY_TEXT = 512


def bounded_event_payload(value: Any) -> Any:
    """Exact bounded payload copy; garbage reads placeholder.

    Only exact builtin shapes survive (subclass hooks never run),
    depth/items/nodes/text capped, non-finite/huge numbers and
    bytes/set/object shapes read ``[unsupported]``/``[truncated]``
    instead of repr. Cycles stop at the depth cap.
    """
    budget = [MAX_PAYLOAD_NODES]

    def walk(node: Any, depth: int) -> Any:
        if budget[0] <= 0 or depth > MAX_PAYLOAD_DEPTH:
            return "[truncated]"
        budget[0] -= 1
        kind = type(node)
        if node is None or kind is bool:
            return node
        if kind is int:
            # event-check-i: beyond JS safe range the sidecar
            # reads back a different number.
            return node if abs(node) <= MAX_CURSOR_SEQ \
                else "[truncated]"
        if kind is float:
            if node != node or abs(node) == float("inf"):
                return "[truncated]"
            return 0.0 if node == 0 else node
        if kind is str:
            if _secret_text(node):
                return "[redacted]"
            if any(ch in _FILLER_GLYPHS for ch in node):
                return "[unsupported]"
            return node[:MAX_PAYLOAD_TEXT]
        if kind is dict:
            out = {}
            seen: set = set()
            # event-check-i: garbage prefix ate the raw slice
            # and hid real keys; shadow duplicate keys silently
            # overwrote.  Bounded scan collects judged items,
            # first canonical spelling wins.
            from itertools import islice
            for key, item in islice(node.items(), 10000):
                if len(out) >= MAX_PAYLOAD_ITEMS:
                    break
                if type(key) is not str:
                    if "[non-string key]" not in out:
                        out["[non-string key]"] = walk(
                            item, depth + 1)
                    continue
                name = event_label(key, MAX_ID)
                if name is None or _sensitive_key(name):
                    continue
                folded = name.casefold()
                if folded in seen:
                    continue
                seen.add(folded)
                out[name] = walk(item, depth + 1)
            return out
        if kind in (list, tuple):
            return [walk(item, depth + 1)
                    for item in list(node)[:MAX_PAYLOAD_ITEMS]]
        if isinstance(node, datetime) and kind is datetime:
            return node
        return "[unsupported]"

    return walk(value, 0)


# --- envelope-check-b: cross-process signal envelope residual ---
# Probe: evil dict/str hooks crashed or forged priority, unknown
# top-level fields were a silent second payload, shadow duplicate
# and shadow attribution keys rode beside the host identity, and
# plain/split secret, secret keys and bidi text rode the payload
# onto the bus.  Judgement here (sole event authority); secret
# shapes delegate payload_value, shadow folding catalog_value.
MAX_SIGNAL_PAYLOAD_BYTES = 7900
_SIGNAL_FIELDS = frozenset(
    {"topic", "payload", "source", "priority", "correlation_id"})
_SIGNAL_ATTRIBUTION = frozenset(
    {"company_id", "space_id", "agent_id", "task_id"})


def _judged_signal_payload(payload: Any):
    """(judged copy, reason): exact JSON shapes, no secret/shadow."""
    from src.common.catalog_value import squashed_key
    from src.common.payload_value import (
        is_unsafe_text, secret_key, secret_text)

    budget = [10000]

    def walk(node: Any, depth: int, top: bool = False):
        budget[0] -= 1
        if budget[0] < 0 or depth > 64:
            return None, "payload_too_large"
        kind = type(node)
        if node is None or kind is bool:
            return node, None
        if kind is int:
            if abs(node) > MAX_CURSOR_SEQ:
                return None, "payload_not_json"
            return node, None
        if kind is float:
            if node != node or abs(node) == float("inf"):
                return None, "payload_not_json"
            return (0.0 if node == 0 else node), None
        if kind is str:
            if is_unsafe_text(node) or secret_text(node):
                return None, "payload_secret"
            return node, None
        if kind is dict:
            out = {}
            seen = set()
            for key, item in node.items():
                if type(key) is not str or len(key) > MAX_ID \
                        or is_unsafe_text(key) or secret_key(key) \
                        or secret_text(key):
                    return None, "payload_secret"
                squashed = squashed_key(key)
                if squashed in seen:
                    return None, "payload_shadow_key"
                seen.add(squashed)
                if top and key not in _SIGNAL_ATTRIBUTION and squashed in {
                        squashed_key(name)
                        for name in _SIGNAL_ATTRIBUTION}:
                    # Shadow attribution beside the host identity.
                    return None, "payload_shadow_key"
                judged, reason = walk(item, depth + 1)
                if reason is not None:
                    return None, reason
                out[key] = judged
            return out, None
        if kind in (list, tuple):
            out = []
            for item in node:
                judged, reason = walk(item, depth + 1)
                if reason is not None:
                    return None, reason
                out.append(judged)
            return out, None
        return None, "payload_not_json"

    return walk(payload, 0, top=True)


def judged_signal_envelope(raw: Any):
    """(envelope, reason): judged cross-process signal envelope.

    Exact dict/keys only (evil hooks never run), unknown fields
    refuse, approval topics refuse (minted server-side only),
    payload is a judged copy within the byte cap.
    """
    import json
    import re

    if type(raw) is not dict:
        return None, "not_object"
    for key in raw:
        if type(key) is not str:
            return None, "unknown_field"
        if key not in _SIGNAL_FIELDS:
            return None, "unknown_field"
    topic = event_label(raw.get("topic"), 256)
    if topic is None or not re.match(
            r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$", topic):
        return None, "bad_topic"
    if topic.startswith(
            ("approval.", "workflow.approval.", "push.approval.")):
        return None, "approval_topic_forbidden"
    payload = raw.get("payload", {})
    if type(payload) is not dict:
        return None, "payload_not_object"
    judged_payload, reason = _judged_signal_payload(payload)
    if reason is not None:
        return None, reason
    try:
        encoded = json.dumps(
            judged_payload, ensure_ascii=False, allow_nan=False,
            separators=JSON_COMPACT_SEPARATORS).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        return None, "payload_not_json"
    if len(encoded) > MAX_SIGNAL_PAYLOAD_BYTES:
        return None, "payload_too_large"
    source = event_label(raw.get("source"), 256)
    if source is None:
        return None, "bad_source"
    priority_raw = raw.get("priority", "normal")
    priority_label = _enum_spelling(priority_raw)
    priority = priority_label.lower() if priority_label else None
    if priority not in PRIORITIES:
        return None, "bad_priority"
    correlation_id = raw.get("correlation_id")
    if correlation_id is not None:
        correlation_id = attribution_id(correlation_id)
        if correlation_id is None:
            return None, "bad_correlation"
    return {"topic": topic, "payload": judged_payload,
            "source": source, "priority": priority,
            "correlation_id": correlation_id}, None


def frame_event_name(raw: Any) -> str:
    """SSE ``event:`` name: judged label or neutral ``event``.

    A tampered type carrying newlines must never forge frames.
    """
    return event_label(raw) or "event"


def summary_text_or_empty(raw: Any) -> str:
    """Bounded redacted summary text (secret forms masked)."""
    if type(raw) is not str:
        return ""
    import re
    from src.common.redaction import redact_text
    masked = re.sub(
        r"(?i)(?:s[.\-_/]k|gh[poprs][.\-_/]|sk[.\-_/])"
        r"[-A-Za-z0-9_]{8,}", "[redacted]", raw)
    # event-check-i: percent/entity/unicode-hyphen secret rode
    # the summary verbatim; mask the offending token only.
    masked = " ".join(
        "[redacted]" if _secret_text(token) else token
        for token in masked[:MAX_SUMMARY_TEXT * 4].split(" "))
    return redact_text(masked)[:MAX_SUMMARY_TEXT]


# AG-UI audit (20261229, MIT, design learned, no code taken):
# typed agent-to-UI event stream.  One run, exactly one
# terminal; nothing renders after it; start/content/end pair
# by id; state deltas only after a snapshot; unknown event
# types are refused, never render-guessed.
_AGUI_EVENTS = (
    "RUN_STARTED", "RUN_FINISHED", "RUN_ERROR",
    "TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT",
    "TEXT_MESSAGE_END", "TOOL_CALL_START", "TOOL_CALL_ARGS",
    "TOOL_CALL_END", "TOOL_CALL_RESULT", "STATE_SNAPSHOT",
    "STATE_DELTA", "MESSAGES_SNAPSHOT", "REASONING_START",
    "REASONING_MESSAGE_CONTENT", "REASONING_END",
)
_AGUI_PAIRED = (
    "TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END",
    "TOOL_CALL_ARGS", "TOOL_CALL_END", "TOOL_CALL_RESULT",
)


def judged_agui_event(event, *, run_open, terminal_seen,
                      open_ids=(), snapshot_seen=False,
                      event_id=None):
    if type(event) is not str or event not in _AGUI_EVENTS:
        if type(event) is not str or not event.strip():
            return None
        return "refuse_unknown_event"
    if type(run_open) is not bool or type(terminal_seen) is not bool \
            or type(snapshot_seen) is not bool:
        return None
    if terminal_seen:
        return "refuse_after_terminal"
    if not run_open and event != "RUN_STARTED":
        return "refuse_no_open_run"
    if event == "STATE_DELTA" and not snapshot_seen:
        return "refuse_delta_without_snapshot"
    if event in _AGUI_PAIRED and event_id is not None:
        if type(event_id) is not str or event_id not in tuple(open_ids):
            return "refuse_unpaired_id"
    return "emit"


def agui_event_may_emit(event, **kwargs):
    return judged_agui_event(event, **kwargs) == "emit"
