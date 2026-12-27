"""RSS source shape judgement sole authority (source-check-b 2026-12-27).

Residual RSS source surfaces (dual-engine rss status +
subscription judgement adapters and their rss_monitor caller
verdict backfill) took tampered shapes straight through: a
container space id stringified (secret fields included) into
the IPC envelope, an unhashable method crashed build_request,
bare-string params crashed, secret-named params rode into the
request, non-mapping responses/errors crashed unwrap while
container error name/message rode repr into the raised error,
transport/sidecar exceptions echoed raw text, a non-mapping
sidecar outcome crashed, and verdict backfill was unjudged --
list indices [-1] returned another Space's subscription,
delete keep indices wrapped, enabled="false" read enabled,
status counts/latest_index were trusted raw. Garbage now
fails closed: only bounded real text, real mappings and
judged params cross; verdicts must be exact TS-emitted
shapes consistent with the staged facts. Envelope/params/
error judgement delegates to failure_value (secret-named
keys drop); the TS cores remain the judgement authority --
this module only refuses shapes they never emit. Data-source
pipelines (source-check) and evidence sources (claim-check)
are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from src.common.failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

__all__ = [
    "rss_display_text",
    "rss_enabled_or_none",
    "rss_envelope_space",
    "rss_fetch_shape_or_none",
    "rss_interval_or_none",
    "rss_ledger_or_none",
    "rss_link_or_empty",
    "rss_text_or_none",
    "rss_validator_or_none",
    "rss_error_parts",
    "rss_method_or_none",
    "rss_params_or_none",
    "rss_status_verdict_or_none",
    "rss_subscription_verdict_or_none",
]

GLOBAL_SPACE = "global_legacy"
_MIN_INTERVAL = 300
_MAX_INTERVAL = 7 * 24 * 3600
_SUB_REASONS = frozenset({
    "bad_facts", "unknown_method", "unknown_phase",
    "space_mismatch", "space_missing"})
_STATUS_REASONS = frozenset({
    "space_mismatch", "space_missing", "unknown_method"})
_VIEW_ERRORS = frozenset({
    "KeyError", "ValueError", "TypeError", "OverflowError",
    "AttributeError"})


def rss_envelope_space(value: Any) -> str:
    return failure_space_or_none(value) or GLOBAL_SPACE


def rss_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def rss_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    # Fact lists (bool arrays / entry facts) nest shallow but
    # run long; wider bounds than the log defaults, and a
    # container past the bound fails closed instead of the
    # cleaner silently truncating half the facts.
    if isinstance(value, Mapping):
        stack = [value]
        seen = set()
        while stack:
            item = stack.pop()
            if isinstance(item, Mapping):
                if id(item) in seen:
                    return None
                seen.add(id(item))
                if len(item) > 100000:
                    return None
                stack.extend(item.values())
            elif isinstance(item, (list, tuple)):
                if id(item) in seen:
                    return None
                seen.add(id(item))
                if len(item) > 100000:
                    return None
                stack.extend(item)
    return failure_params_or_none(
        value, max_depth=12, max_items=100000)


def rss_error_parts(error: Any, *, status: bool) -> Dict[str, Any]:
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = (
            "rss status core refused" if status
            else "rss subscription core refused")
    reasons = _STATUS_REASONS if status else _SUB_REASONS
    if parts["reason"] not in reasons:
        parts["reason"] = None
    return parts


def _plain(value: Any) -> Optional[Dict[str, Any]]:
    if type(value) is not dict:
        return None
    return {key: dict.get(value, key) for key in dict.keys(value)}


def _exact_int(value: Any) -> Optional[int]:
    return value if type(value) is int else None


def _bool_list(value: Any) -> Optional[list]:
    if type(value) is not list:
        return None
    if any(type(item) is not bool for item in value):
        return None
    return value


def _indices(value: Any, length: int) -> Optional[list]:
    if type(value) is not list:
        return None
    if any(type(i) is not int or i < 0 or i >= length
           for i in value):
        return None
    if len(set(value)) != len(value):
        return None
    return value


def _interval_bad(params: Dict[str, Any]) -> Optional[str]:
    """None = in range, else the TS action for these facts."""
    if params.get("interval_error") is True:
        return "raise:interval_probe"
    value = _exact_int(params.get("interval_value"))
    if value is None:
        return "bad"
    if value < _MIN_INTERVAL or value > _MAX_INTERVAL:
        return "refuse_interval_range"
    return None


def rss_subscription_verdict_or_none(
        verdict: Any, params: Any) -> Optional[Dict[str, Any]]:
    v = _plain(verdict)
    p = _plain(params) if type(params) is dict else None
    if v is None or p is None:
        return None
    phase = p.get("phase")
    if type(phase) is not str:
        return None
    action = v.get("action")
    if type(action) is not str:
        return None
    # A staged probe error is raised first by the TS core.
    source = p.get("error_source")
    if source is not None:
        if type(source) is not str or not source:
            return None
        return v if v == {"action": "raise", "source": source} \
            else None
    if action == "raise":
        allowed = set()
        if phase in ("interval", "add_gate", "update_gate"):
            allowed.add("interval_probe")
        if phase in ("add_gate", "update_gate"):
            allowed.add("url_probe")
        if set(v) != {"action", "source"} \
                or v.get("source") not in allowed:
            return None
        if v["source"] == "interval_probe" \
                and p.get("interval_error") is not True:
            return None
        if v["source"] == "url_probe" \
                and p.get("url_error") is not True:
            return None
        return v
    if phase == "space":
        if type(p.get("space_empty")) is not bool:
            return None
        expect = "refuse_space" if p["space_empty"] else "ok"
        return v if v == {"action": expect} else None
    if phase == "interval":
        bad = _interval_bad(p)
        if bad == "bad":
            return None
        if bad:
            return v if v == {"action": bad} else None
        return v if v == {"action": "ok",
                          "interval": p["interval_value"]} else None
    if phase == "add_gate":
        if type(p.get("name_empty")) is not bool \
                or type(p.get("url_error")) is not bool \
                or type(p.get("enabled")) is not bool \
                or _exact_int(p.get("name_length")) is None \
                or p["name_length"] < 0:
            return None
        if p["name_empty"]:
            return v if v == {"action": "refuse_name"} else None
        if p["url_error"]:
            return None  # raise shape handled above
        bad = _interval_bad(p)
        if bad == "bad":
            return None
        if bad:
            return v if v == {"action": bad} else None
        return v if v == {
            "action": "ok",
            "name_keep": min(p["name_length"], 80),
            "interval": p["interval_value"],
            "enabled": p["enabled"]} else None
    if phase == "add_cap":
        eq = _bool_list(p.get("space_eq"))
        cap = p.get("cap", 200)
        if eq is None or _exact_int(cap) is None or cap < 0:
            return None
        expect = "refuse_cap" if sum(eq) >= cap else "ok"
        return v if v == {"action": expect} else None
    if phase == "id_collision":
        matches = _bool_list(p.get("matches"))
        if matches is None:
            return None
        return v if v == {"action": "ok",
                          "collision": any(matches)} else None
    if phase == "list":
        eq = _bool_list(p.get("space_eq"))
        if eq is None:
            return None
        indices = [i for i, flag in enumerate(eq) if flag]
        return v if v == {"action": "ok",
                          "indices": indices} else None
    if phase == "find":
        id_eq = _bool_list(p.get("id_eq"))
        space_eq = _bool_list(p.get("space_eq"))
        if id_eq is None or space_eq is None \
                or len(id_eq) != len(space_eq) \
                or type(p.get("space_present")) is not bool:
            return None
        index = next(
            (i for i, flag in enumerate(id_eq)
             if flag and (not p["space_present"] or space_eq[i])),
            -1)
        expect = ({"action": "found", "index": index}
                  if index >= 0 else {"action": "refuse_missing"})
        return v if v == expect else None
    if phase == "update_gate":
        for key in ("name_present", "name_empty", "url_present",
                    "url_error", "interval_present",
                    "enabled_present", "enabled"):
            if type(p.get(key)) is not bool:
                return None
        if _exact_int(p.get("name_length")) is None \
                or p["name_length"] < 0:
            return None
        if p["name_present"] and p["name_empty"]:
            return v if v == {"action": "refuse_name"} else None
        if p["url_present"] and p["url_error"]:
            return None
        if p["interval_present"]:
            bad = _interval_bad(p)
            if bad == "bad":
                return None
            if bad:
                return v if v == {"action": bad} else None
        return v if v == {
            "action": "ok",
            "name_keep": (min(p["name_length"], 80)
                          if p["name_present"] else None),
            "clear_validators": p["url_present"],
            "interval": (p["interval_value"]
                         if p["interval_present"] else None),
            "enabled": (p["enabled"]
                        if p["enabled_present"] else None)} else None
    if phase == "delete":
        pairs = {}
        for name in ("sub", "entry", "seen"):
            id_eq = _bool_list(p.get(f"{name}_id_eq"))
            space_eq = _bool_list(p.get(f"{name}_space_eq"))
            if id_eq is None or space_eq is None \
                    or len(id_eq) != len(space_eq):
                return None
            pairs[name] = (id_eq, space_eq)
        id_eq, space_eq = pairs["sub"]
        index = next(
            (i for i, flag in enumerate(id_eq)
             if flag and space_eq[i]), -1)
        if index < 0:
            return v if v == {"action": "refuse_missing"} else None
        expect = {"action": "ok", "index": index}
        for name, key in (("sub", "keep_subscriptions"),
                          ("entry", "keep_entries"),
                          ("seen", "keep_seen")):
            a, b = pairs[name]
            expect[key] = [i for i in range(len(a))
                           if not (a[i] and b[i])]
        return v if v == expect else None
    return None


def _entry_facts(params: Dict[str, Any]) -> Optional[list]:
    entries = params.get("entries")
    if type(entries) is not list:
        return None
    out = []
    for entry in entries:
        row = _plain(entry)
        if row is None:
            return None
        out.append(row)
    return out


def _kept_space_indices(params: Dict[str, Any],
                        entries: list) -> Optional[set]:
    space_code = _exact_int(params.get("space_code"))
    if space_code is None:
        return None
    return {i for i, row in enumerate(entries)
            if _exact_int(row.get("space_code")) == space_code}


def rss_status_verdict_or_none(
        verdict: Any, method: Any,
        params: Any) -> Optional[Dict[str, Any]]:
    v = _plain(verdict)
    p = _plain(params) if type(params) is dict else None
    if v is None or p is None or type(method) is not str:
        return None
    entries = _entry_facts(p)
    if entries is None:
        return None
    in_space = _kept_space_indices(p, entries)
    if in_space is None:
        return None
    if method == "entries":
        if set(v) != {"kept", "error"}:
            return None
        kept = _indices(v.get("kept"), len(entries))
        error = v.get("error")
        if kept is None or not set(kept) <= in_space:
            return None
        if error is not None:
            if error not in _VIEW_ERRORS or kept:
                return None
            return v
        limit = _plain(p.get("limit"))
        if limit is None or type(limit.get("truthy")) is not bool:
            return None
        if not limit["truthy"]:
            return v if not kept else None
        if type(limit.get("error")) is str:
            return None  # TS returns that error, handled above
        value = limit.get("value")
        if type(value) is not str or len(value) > 18:
            # Caller stages str(int(limit)); a longer digit
            # string is not a staged fact (and int() of it
            # can crash past the digit limit).
            if type(value) is str and value.lstrip("-").isdigit():
                count = len(in_space) if not value.startswith("-") else 0
                return v if len(kept) <= count else None
            return None
        try:
            count = int(value)
        except ValueError:
            return None
        if len(kept) > max(0, min(count, len(in_space))):
            return None
        return v
    if method == "status":
        error = v.get("error")
        if set(v) == {"error"}:
            return v if error in _VIEW_ERRORS else None
        if set(v) != {"subscriptions", "enabled", "entries",
                      "failing", "latest_index",
                      "latest_at_from", "error"} \
                or error is not None:
            return None
        space_code = p["space_code"]
        subs = p.get("subs")
        failure = p.get("failure_codes")
        first = p.get("first_entry_space_codes")
        if type(subs) is not list or type(failure) is not list \
                or type(first) is not list:
            return None
        kept_subs = []
        for sub in subs:
            row = _plain(sub)
            if row is None:
                return None
            if _exact_int(row.get("space_code")) == space_code:
                kept_subs.append(row)
        failure_set = {c for c in failure
                       if _exact_int(c) is not None}
        expect = {
            "subscriptions": len(kept_subs),
            "enabled": sum(1 for r in kept_subs
                           if r.get("enabled") is True),
            "entries": sum(
                1 for c in first
                if _exact_int(c) == space_code),
            "failing": sum(
                1 for r in kept_subs
                if _exact_int(r.get("status_code"))
                in failure_set),
        }
        for key, value in expect.items():
            if v.get(key) != value or type(v.get(key)) is not int:
                return None
        latest = v.get("latest_index")
        if latest is None:
            if in_space or v.get("latest_at_from") is not None:
                return None
            return v
        if _exact_int(latest) is None or latest not in in_space:
            return None
        row = entries[latest]
        if row.get("has_title") is not True:
            return None
        expect_from = ("published_at"
                       if row.get("published_truthy") is True
                       else "fetched_at")
        return v if v.get("latest_at_from") == expect_from \
            else None
    return None


# ---------------------------------------------------------------------------
# Subscription residual shapes (rss-check 2026-12-27): the write
# face stringified containers into the ledger (name repr with
# secret fields), enabled="false" read enabled, float intervals
# truncated, evil str hooks echoed secrets, the ledger accepted
# duplicate keys (later wins, subscriptions silently dropped),
# NaN constants and secret extra keys riding list/status/save,
# garbage fetcher results crashed the caller or stored a
# container etag repr, and feed links/titles kept control and
# bidi characters. Only exact bounded shapes pass now.
# ---------------------------------------------------------------------------

import json as _json
import math as _math
import unicodedata as _unicodedata
from urllib.parse import urljoin as _urljoin
from urllib.parse import urlparse as _urlparse

_MAX_LEDGER_CHARS = 64 * 1024 * 1024
_LEDGER_FIELDS = {
    "subscriptions": {
        "id": "text", "space_id": "text", "name": "text",
        "url": "text", "interval_seconds": "int",
        "enabled": "bool", "created_at": "number",
        "last_fetch_at": "number", "last_status": "text",
        "last_error": "text", "consecutive_failures": "int",
        "etag": "text", "last_modified": "text"},
    "entries": {
        "id": "text", "key": "text", "link_key": "text",
        "space_id": "text", "subscription_id": "text",
        "source_name": "text", "title": "text", "link": "text",
        "summary": "text", "published_at": "number",
        "fetched_at": "number"},
    "seen_keys": {
        "space_id": "text", "subscription_id": "text",
        "key": "text", "link_key": "text"},
}


def _bad_char(ch: str, *, whitespace: bool = False) -> bool:
    if ch in ("\u200c", "\u200d"):  # ZWNJ/ZWJ are legitimate
        return False
    category = _unicodedata.category(ch)
    if category in ("Cf", "Zl", "Zp", "Cs"):
        return True
    if category == "Cc" and not (whitespace and ch in "\t\n\r"):
        return True
    return False


def rss_text_or_none(value: Any, max_len: int = 8192,
                     *, whitespace: bool = False) -> Optional[str]:
    """Exact bounded text only; subclasses/hooks never run."""
    if type(value) is not str or len(value) > max_len:
        return None
    if any(_bad_char(ch, whitespace=whitespace) for ch in value):
        return None
    return value


def rss_display_text(value: Any, limit: int = 500) -> str:
    """Feed display text: plain copy, spoofing chars removed."""
    if not isinstance(value, str):
        return ""
    text = str.__str__(value)
    text = "".join(
        " " if _bad_char(ch, whitespace=True) else ch
        for ch in text)
    return " ".join(text.split())[:limit]


def rss_enabled_or_none(value: Any) -> Optional[bool]:
    # Legacy normalisation keeps exact bool / int 0/1; the
    # dangerous shapes are false-strings and containers.
    if type(value) is bool:
        return value
    if type(value) is int and value in (0, 1):
        return bool(value)
    return None


def rss_interval_or_none(value: Any) -> Optional[int]:
    # Legacy int() truncation of finite floats stays; bool,
    # strings and containers refuse.
    if type(value) is int:
        return value
    if type(value) is float and _math.isfinite(value):
        return int(value)
    return None


def rss_validator_or_none(value: Any) -> Optional[str]:
    text = rss_text_or_none(value, 512)
    if text is None:
        return None
    cleaned = text.strip()
    if not cleaned or any(ord(ch) < 0x20 or ord(ch) == 0x7F
                           for ch in cleaned):
        return None
    return cleaned


def rss_link_or_empty(raw: Any, base_url: Any = None) -> str:
    link = rss_text_or_none(raw, 8192)
    if link is None:
        return ""
    link = link.strip()
    if link and type(base_url) is str and base_url:
        link = _urljoin(base_url, link)
    if len(link) > 2048 or "\\" in link:
        return ""
    if any(_bad_char(ch) or ord(ch) <= 0x20 for ch in link):
        return ""
    if _urlparse(link).scheme not in ("http", "https"):
        return ""
    return link


def _ledger_field(kind: str, value: Any) -> Any:
    if value is None:
        return None
    if kind == "text":
        return rss_text_or_none(value)
    if kind == "bool":
        return value if type(value) is bool else None
    if kind == "int":
        return value if type(value) is int else None
    if type(value) is int:
        return value
    if type(value) is float and _math.isfinite(value):
        return value
    return None


def rss_ledger_or_none(text: Any) -> Optional[Dict[str, Any]]:
    """Strict ledger parse; None = corrupt, preserve the file.

    Duplicate keys and NaN/Infinity constants are ambiguous
    and refuse; unknown top/row keys (secret-shaped included)
    and wrong-typed fields drop on the read face.
    """
    if type(text) is not str or len(text) > _MAX_LEDGER_CHARS:
        return None

    def no_dupes(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    def no_constant(name):
        raise ValueError("non-finite constant")

    try:
        raw = _json.loads(text, object_pairs_hook=no_dupes,
                          parse_constant=no_constant)
    except (ValueError, RecursionError):
        return None
    if type(raw) is not dict:
        return None
    state: Dict[str, Any] = {}
    for section, fields in _LEDGER_FIELDS.items():
        rows = raw.get(section, [])
        if type(rows) is not list or len(rows) > 1000000:
            return None
        cleaned = []
        for row in rows:
            if type(row) is not dict:
                return None
            cleaned.append({
                key: _ledger_field(kind, row[key])
                for key, kind in fields.items() if key in row})
        state[section] = cleaned
    return state


def rss_fetch_shape_or_none(fetched: Any) -> Optional[Dict[str, Any]]:
    """Judge an injected/default fetcher result shape."""
    try:
        status = fetched.status
        body = fetched.body
        headers = fetched.headers
        truncated = getattr(fetched, "truncated", False)
    except Exception:  # noqa: BLE001 - garbage shape, neutral
        return None
    if type(status) is not int or not 100 <= status <= 599:
        return None
    if type(truncated) is not bool:
        return None
    if not isinstance(body, (bytes, bytearray)):
        return None
    if headers is None:
        headers = {}
    if type(headers) is not dict or len(headers) > 200:
        return None
    clean_headers = {}
    for key, value in headers.items():
        name = rss_text_or_none(key, 128)
        val = rss_text_or_none(value, 4096)
        if name is None or val is None:
            continue
        clean_headers[name.lower()] = val
    return {"status": status, "body": bytes(body),
            "headers": clean_headers, "truncated": truncated}
