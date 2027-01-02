"""Hermes session lifecycle model, ported for Jarvis (core fusion 2026-12-19).

Upstream: NousResearch/hermes-agent f475d8c (MIT)
``agent/runtime_session_lifecycle.py`` (lifecycle ops: create / title /
title_source / next_title / activity / end / lifecycle statuses),
``agent/runtime_session_store.py`` (assignment-bound worker RPC facade;
explicitly NOT a complete SessionDB substitute) and
``agent/session_persistence.py`` (AIAgent transcript-flush mixin).

Jarvis is a single process with no worker/owner split, so the RPC facade
and the AIAgent mixin are not transplanted -- that would create a second
session truth. What is ported is the lifecycle *model and semantics* as a
pure core; ``src/ai/conversation_store.py`` (chat_sessions) is the sole
persistence authority implementing it, and ``src/gateway/chat.py`` wires
it with Space binding. Space isolation and approval invariants are added
in that layer, never by weakening this model.

Flag: JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED, default ON; explicit
0/false/no/off rolls back the gateway lifecycle wiring (ended-session
send refusal + activity touch). The title single-authority convergence
does not roll back to dual-write; that is a data-format convergence
reverted only by reverting the commit.

Judgement sole authority (dual-engine 187A): the lifecycle verdicts
(env flag parsing, title-source validation, auto-title allowance,
next-title lineage slot selection, activity-label / end-reason
whitespace collapse + strip + cap (+ default), safe filename
component sanitise + strip + cap + hash-suffix selection) live ONLY
in the TS core ``sidecar/src/session-lifecycle-judgement.ts`` (IPC
``session.lifecycle``, global_legacy envelope); the former Python
judgement in this module was deleted. This module is now a thin
adapter probing in the old order and extracting typed facts
(per-codepoint classes, equality-probe booleans, candidate-number
facts, symbol codes); titles, labels and session ids never cross
IPC and are refilled locally. The env/iteration probes and the
hashlib digest stay Python data plane. Core unavailable fails
closed -- no lifecycle verdict is fabricated locally.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

TITLE_SOURCES = ("user", "derived", "llm")
AUTO_TITLE_SOURCES = ("derived", "llm")
LIFECYCLE_STATUSES = ("active", "ended")
ACTIVITY_LABEL_MAX = 120
END_REASON_MAX = 120

_OFF_ALPHABET = "0falseno"

# Deterministic-verdict memo (database-7cc438cf229b): the enabled
# flag and the bounded label clean are pure functions of their
# exact input, yet every history read re-ran both TS judgements
# over IPC (3 supervisor calls per read; 20-session mount).
# Memoise by (client identity, phase, exact input); resolving
# the client first keeps core-unavailable fail-closed (a dead /
# swapped client never serves a cached verdict), failures are
# never cached, and the client ref is held so its id cannot be
# reused by a different client. Bounded; clear-on-full.
_VERDICT_CACHE: dict = {}
_VERDICT_CACHE_MAX = 256


def _verdict_client():
    from src.dual_engine.session_lifecycle_judgement import (
        default_client)
    return default_client()


def _verdict_cache_get(client, phase: str, key):
    entry = _VERDICT_CACHE.get((id(client), phase, key))
    return entry[1] if entry is not None else None


def _verdict_cache_put(client, phase: str, key, value) -> None:
    if len(_VERDICT_CACHE) >= _VERDICT_CACHE_MAX:
        _VERDICT_CACHE.clear()
    _VERDICT_CACHE[(id(client), phase, key)] = (client, value)


def _judge(phase: str, params: dict[str, Any],
           errors: dict[str, BaseException],
           text_len: int = 0) -> dict[str, Any]:
    from src.common.session_value import lifecycle_verdict_or_none
    from src.dual_engine.session_lifecycle_judgement import judge

    verdict = lifecycle_verdict_or_none(
        phase, judge("session_lifecycle", {"phase": phase, **params}),
        text_len)
    if verdict is None:
        raise RuntimeError("session lifecycle verdict refused")
    if verdict["action"] == "raise":
        error = errors.get(verdict["source"])
        if error is None:
            raise RuntimeError("session lifecycle verdict refused")
        raise error
    return verdict


def session_lifecycle_enabled() -> bool:
    errors: dict[str, BaseException] = {}
    normalized = ""
    try:
        raw = os.environ.get("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED")
        normalized = (raw or "").strip().lower()
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["env_probe"] = exc
    symbols = [
        _OFF_ALPHABET.index(ch) + 1 if ch in _OFF_ALPHABET else 0
        for ch in normalized
    ]
    client = None
    if not errors:
        client = _verdict_client()
        cached = _verdict_cache_get(client, "enabled", normalized)
        if cached is not None:
            return cached
    verdict = _judge(
        "enabled",
        {"symbols": symbols,
         **({"error_source": "env_probe"} if errors else {})},
        errors,
    )
    enabled = bool(verdict["enabled"])
    if client is not None:
        _verdict_cache_put(client, "enabled", normalized, enabled)
    return enabled


def _validate_source(source: str, candidates: tuple,
                     kind: str, message: str) -> str:
    errors: dict[str, BaseException] = {}
    probes: list[dict[str, Any]] = []
    for index, candidate in enumerate(candidates):
        try:
            eq = candidate is source or bool(candidate == source)
        except BaseException as exc:  # noqa: BLE001 - TS selects source
            name = f"eq_{index}"
            errors[name] = exc
            probes.append({"error": name})
            break
        probes.append({"eq": eq})
        if eq:
            break
    verdict = _judge(
        "validate_source", {"kind": kind, "probes": probes}, errors)
    if verdict.get("action") != "valid":
        raise ValueError(message)
    return source


def validate_title_source(source: str) -> str:
    return _validate_source(
        source, TITLE_SOURCES, "title", "invalid title source")


def validate_auto_title_source(source: str) -> str:
    # Upstream set_auto_title: automatic titles are derived/llm only;
    # 'user' is reserved for explicit renames.
    return _validate_source(
        source, AUTO_TITLE_SOURCES, "auto",
        "invalid automatic title source")


def auto_title_allowed(current_title: str, current_source: str | None) -> bool:
    """An automatic title may fill/replace only a non-user title."""
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    try:
        params["eq_user"] = bool(current_source == "user")
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["eq_user"] = exc
        params["eq_error"] = "eq_user"
    try:
        params["title_truthy"] = bool((current_title or "").strip())
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["title_strip"] = exc
        params["title_error"] = "title_strip"
    verdict = _judge("auto_title_allowed", params, errors)
    return bool(verdict["allowed"])


def next_title_in_lineage(base_title: str, existing_titles) -> str:
    """Upstream get_next_title_in_lineage: first free 'Base (n)' name."""
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    base = ""
    try:
        base = (base_title or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["base_strip"] = exc
        params["base_error"] = "base_strip"
    params["base_empty"] = not base
    items: list[dict[str, Any]] = []
    prefix = f"{base} ("
    try:
        for title in existing_titles:
            try:
                stripped = str(title or "").strip()
            except BaseException as exc:  # noqa: BLE001
                name = f"item_{len(items)}"
                errors[name] = exc
                items.append({"error": name})
                break
            match = 0
            if stripped == base:
                match = 1
            elif stripped.startswith(prefix) and stripped.endswith(")"):
                middle = stripped[len(prefix):-1]
                if middle.isdigit() and len(middle) <= 18:
                    number = int(middle)
                    if number >= 2 and f"{base} ({number})" == stripped:
                        match = number
            items.append({"match": match})
    except BaseException as exc:  # noqa: BLE001 - iteration probe
        name = f"item_{len(items)}"
        errors[name] = exc
        items.append({"error": name})
    params["items"] = items
    verdict = _judge("next_title", params, errors)
    if verdict.get("action") == "empty_base":
        raise ValueError("base_title must not be empty")
    number = int(verdict["n"])
    return base if number == 0 else f"{base} ({number})"


def _clean(value: Any, cap: Any, phase: str) -> str:
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    text = ""
    try:
        text = str(value or "")
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["text_probe"] = exc
        params["error_source"] = "text_probe"
    params["classes"] = [1 if ch.isspace() else 0 for ch in text]
    if cap is None:
        params["cap"] = len(text) + 8
    elif isinstance(cap, bool):
        params["cap"] = int(cap)
    elif isinstance(cap, int):
        params["cap"] = cap
    else:
        try:
            "ab"[:cap]
        except BaseException as exc:  # noqa: BLE001 - slice probe
            if "error_source" not in params:
                errors["cap_probe"] = exc
                params["error_source"] = "cap_probe"
        params["cap"] = 120
    verdict = _judge(phase, params, errors, len(text))
    if verdict.get("action") == "default":
        return "ended"[: int(verdict["take"])]
    return "".join(
        " " if start < 0 else text[start:end]
        for start, end in verdict["segments"]
    )


def _clean_memoised(value, cap: int, phase: str) -> str:
    # Exact-input memo (see _VERDICT_CACHE): only plain bounded
    # strings memoise; evil/non-str shapes keep the probe path.
    if type(value) is not str or len(value) > 512:
        return _clean(value, cap, phase)
    client = _verdict_client()
    cached = _verdict_cache_get(client, phase, value)
    if cached is not None:
        return cached
    cleaned = _clean(value, cap, phase)
    _verdict_cache_put(client, phase, value, cleaned)
    return cleaned


def clean_activity_label(description) -> str:
    """Bounded single-line activity label; never stores transcript text."""
    return _clean_memoised(
        description, ACTIVITY_LABEL_MAX, "clean_label")


def clean_end_reason(end_reason) -> str:
    return _clean_memoised(end_reason, END_REASON_MAX, "clean_reason")


def safe_session_filename_component(session_id: str) -> str:
    """Ported from upstream session_persistence._safe_session_filename_component.

    Path-safe component for a possibly untrusted session id: non
    [A-Za-z0-9_-] becomes '_', capped, plus a content hash when changed
    so distinct ids cannot collide.
    """
    errors: dict[str, BaseException] = {}
    params: dict[str, Any] = {}
    raw = ""
    try:
        raw = str(session_id or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects source
        errors["raw_probe"] = exc
        params["error_source"] = "raw_probe"
    classes = []
    for ch in raw:
        if ch == "_":
            classes.append(3)
        elif ch == ".":
            classes.append(2)
        elif ch == "-" or ch.isalnum():
            classes.append(1)
        else:
            classes.append(0)
    params["classes"] = classes
    verdict = _judge("safe_component", params, errors, len(raw))
    if verdict.get("use_session"):
        sanitized = "session"
    else:
        start, end = int(verdict["start"]), int(verdict["end"])
        sanitized = "".join(
            ch if classes[index] not in (0, 2) else "_"
            for index, ch in enumerate(raw[start:end], start)
        )
    if not verdict.get("needs_digest"):
        return sanitized
    digest = hashlib.sha256(
        raw.encode("utf-8", errors="surrogatepass")).hexdigest()[:12]
    return f"{sanitized}_{digest}"
