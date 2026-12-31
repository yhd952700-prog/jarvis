"""Reasoning residual shape judgement sole authority
(reasoning-check 2026-12-28).

Chain-of-thought / deductive / ReAct faces only; reflection
scoring stays with score_value, trace rendering with
trace_value (delegated, never copied). Before this, a ReAct
decision could execute a tool outside ``available_tools``,
an empty/garbage final answer read success, garbage
decision/result shapes crashed the loop, cyclic action
input recursed the no-progress hash, deductive shadow
spellings (fullwidth/trailing space) were a second fact
identity while empty/filler/secret facts fired rules,
``conclusion`` rode ``to_dict`` raw, a bare-string context
split per character, provider garbage rode as conclusion,
CoT finalize accepted unknown/duplicate premises and a
second final conclusion, contradiction substrings matched
inside words (``all`` in ``small``, ``no`` in ``know``),
and dataclass reprs leaked secret content/metadata.
Judgement only; valid shapes pass through unchanged.
"""
from __future__ import annotations

import hashlib
import unicodedata
from typing import Any, Optional

MAX_ITEMS = 1000
MAX_TEXT_CHARS = 20000


def _second_identity_refused(text: str) -> bool:
    """Space-token/synonym-namespace/wrapped/variant/leet
    second identity (reasoning-check-b): ``teacher
    account:alice`` / ``lead human<CJK>alice`` / ``team
    nu11`` / ``【alice】`` / ``alice\\u2022bob`` /
    ``tenant:alice`` rode reasoning text, deductive facts
    and tool names beside the bare identity while the
    mascot/member/agent faces already refused them.
    Judgement delegates to the mascot/compliance/principal
    authorities; prose (``the null hypothesis is true`` /
    ``read:docs guide`` / ``modern \\u2022 calm``), bare
    email and model names keep."""
    import re

    from .compliance_value import _namespace_rest
    from .mascot_value import (
        _leet_reserved, _space_token_identity_refused,
        _synonym_namespace_refused)
    from .principal_names import identity_edge_refused
    if _space_token_identity_refused(text) \
            or _synonym_namespace_refused(text):
        return True
    # Edge judgement is single-identity shaped; prose
    # sentences keep their terminal punctuation, a wrapped
    # token anywhere still refuses.
    if text and not any(ch.isspace() for ch in text) \
            and identity_edge_refused(text) \
            and not (text[0].isascii() and text[-1].isascii()):
        return True
    if any(len(token) > 2
           and token[:1] in "«‹「『〈《【〔〖"
           and token[-1:] in "»›」』〉》】〕〗"
           for token in text.split()):
        return True
    if re.search(r"[^\W\d_][\u2022\u2044\u00b7\u0589"
                 r"\u0964\u2237][^\W\d_]", text):
        return True
    if any(_namespace_rest(token) is not None
           for token in text.split()):
        return True
    return any(ch.isdigit() for ch in text) \
        and _leet_reserved(text)


def reasoning_text_or_none(value: Any,
                           required: bool = False) -> Optional[str]:
    """One reasoning text: trace-judged, no filler/secret;
    required text must carry visible substance."""
    from .path_value import filler_or_noncharacter
    from .trace_value import judged_text_or_none
    if type(value) is not str or len(value) > MAX_TEXT_CHARS:
        return None
    if filler_or_noncharacter(value):
        return None
    if _second_identity_refused(value):
        return None
    judged = judged_text_or_none(value)
    if judged is None:
        return None
    if required and not judged.strip():
        return None
    return judged


def fact_key_or_none(value: Any) -> Optional[str]:
    """One deductive fact identity: NFKC + whitespace-folded
    canonical spelling, so shadow spellings are one fact;
    empty/filler/secret facts never fire."""
    if type(value) is not str or len(value) > MAX_TEXT_CHARS:
        return None
    folded = " ".join(unicodedata.normalize("NFKC", value).split())
    if not folded:
        return None
    return reasoning_text_or_none(folded, required=True)


def tool_name_or_none(value: Any) -> Optional[str]:
    """One tool identity: NFKC-folded exact token; filler,
    entity/injection and whitespace spellings refused."""
    if type(value) is not str or len(value) > 200:
        return None
    folded = unicodedata.normalize("NFKC", value).strip()
    if not folded or any(ch.isspace() for ch in folded):
        return None
    if any(ch in folded for ch in ";|,<>&?#\"'()[]{}"):
        return None
    from .path_value import filler_or_noncharacter
    if filler_or_noncharacter(folded):
        return None
    if _second_identity_refused(folded):
        return None
    return folded


def shadow_enum_value_or_none(value: Any,
                              values: Any) -> Optional[str]:
    """One enum vocabulary word (reasoning-check-b): wrapped/
    leet/fullwidth spellings (``【analytical】`` /
    ``cr3ative``) read the true word beside the bare
    spelling, garbage reads None.  Shadow folding delegates
    to retention; exact values keep."""
    if type(value) is not str or len(value) > 200 or type(values) not in (
            tuple, list, set, frozenset, dict):
        return None
    from .retention_value import shadow_word
    folded = shadow_word(unicodedata.normalize(
        "NFKC", value).strip().strip(
            "[](){}«»‹›「」『』〈〉《》【】〔〕〖〗"))
    for candidate in values:
        if type(candidate) is str \
                and shadow_word(candidate) == folded:
            return candidate
    return None


def judged_tools(value: Any) -> list:
    """available_tools: list/tuple of tool names only; a bare
    string never splits per character."""
    if value is None:
        return []
    if type(value) not in (list, tuple):
        raise TypeError("available_tools must be a list or tuple")
    if len(value) > MAX_ITEMS:
        raise ValueError("available_tools exceeds cap")
    tools = []
    for item in value:
        name = tool_name_or_none(item)
        if name is not None and name not in tools:
            tools.append(name)
    return tools


def judged_context(value: Any) -> list:
    """Reason context: list/tuple of judged texts only."""
    if value is None:
        return []
    if type(value) not in (list, tuple):
        raise TypeError("context must be a list or tuple of str")
    if len(value) > MAX_ITEMS:
        raise ValueError("context exceeds cap")
    out = []
    for item in value:
        text = reasoning_text_or_none(item, required=True)
        if text is None:
            raise ValueError("context entries must be judged text")
        out.append(text)
    return out


def judged_reasoning_mapping(value: Any) -> dict:
    """ReAct context/action-input mapping (reasoning-check-b):
    sensitive/shadow keys and labelled values delegate to the
    report params authority (first spelling wins); entries
    whose string values are second-identity/labelled
    reasoning text drop instead of riding raw to the
    thinker/actor.  Ordinary keys/values keep."""
    from .report_value import judged_report_params
    cleaned = judged_report_params(value)
    if not cleaned:
        return {}

    def keep(item: Any, depth: int = 0) -> bool:
        if depth > 8:
            return False
        if type(item) is str:
            return reasoning_text_or_none(item) is not None
        if type(item) is dict:
            return all(keep(v, depth + 1) for v in item.values())
        if type(item) in (list, tuple):
            return all(keep(v, depth + 1) for v in item)
        return True

    return {key: item for key, item in cleaned.items()
            if keep(item)}


def action_key(value: Any) -> str:
    """Bounded, cycle-safe, type-tagged action identity for
    no-progress detection; never recurses unbounded and
    ``1`` / ``"1"`` / ``True`` are distinct actions."""
    parts: list = []
    budget = [10000]

    def walk(item: Any, depth: int, seen: frozenset) -> None:
        if budget[0] <= 0:
            parts.append("<truncated>")
            return
        budget[0] -= 1
        if item is None or type(item) in (bool, int, float):
            parts.append(f"{type(item).__name__}:{item!r}")
        elif type(item) is str:
            parts.append(f"str:{item[:1000]!r}")
        elif type(item) in (list, tuple):
            if depth > 20 or id(item) in seen:
                parts.append("<cycle>")
                return
            parts.append("list[" if type(item) is list else "tuple[")
            for child in list(item)[:1000]:
                walk(child, depth + 1, seen | {id(item)})
            parts.append("]")
        elif type(item) is dict:
            if depth > 20 or id(item) in seen:
                parts.append("<cycle>")
                return
            parts.append("dict{")

            def _key_text(key):
                # Only exact scalars repr safely; a subclass/tuple
                # key repr hook must not crash identity hashing.
                if key is None or type(key) in (bool, int, float, str):
                    return f"{type(key).__name__}:{key!r:.200}"
                return f"{type(key).__name__}:"
            entries = sorted(
                list(item.items())[:1000],
                key=lambda kv: _key_text(kv[0]))
            for key, child in entries:
                parts.append(_key_text(key) + "=")
                walk(child, depth + 1, seen | {id(item)})
            parts.append("}")
        else:
            parts.append(f"other:{type(item).__name__}")

    walk(value, 0, frozenset())
    return hashlib.sha256(
        "\x00".join(parts).encode("utf-8", "replace")).hexdigest()
