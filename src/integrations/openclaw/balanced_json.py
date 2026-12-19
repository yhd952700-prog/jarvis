"""Balanced-JSON fragment extraction, code-level ported for Jarvis.

Provenance
----------
Upstream project : OpenClaw (openclaw/openclaw) @ 66c4daa
Upstream path    : packages/normalization-core/src/balanced-json.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported)
Copyright header : none in the source file; covered by the repository
                   root LICENSE (MIT, Copyright (c) 2026 OpenClaw
                   Foundation). The root THIRD_PARTY_NOTICES.md does
                   not mention balanced-json or normalization-core.
License          : MIT; full text bundled verbatim as LICENSE.txt in
                   this package and reproduced in
                   THIRD_PARTY_NOTICES.md.

Port type: code-level rewrite TypeScript -> Python. The stack scan,
quoted-string/escape handling, skip_quoted_openers mode, opener
restriction, and start/end index contract are carried over item by
item; no TypeScript source text is copied verbatim. Modified for
Jarvis: feature flag (default ON since 2026-12-19, explicit
0/false/no/off rolls back), dataclass result, opener
validation, Python naming/typing.

Formerly wired into src/ai/planner/parser.py; that duplicate planning
surface was deleted 2026-12-19 (backend-five3 orch shard, production
planning = llm_decomposer + planner_contract). Port retained pending
owner-line delete-or-rewire decision; not wired into any path.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass

ENABLED_ENV = "JARVIS_OPENCLAW_BALANCED_JSON_ENABLED"

_OPENERS = ("{", "[")


class OpenClawBalancedJsonDisabled(RuntimeError):
    """Raised when the balanced-JSON port is used while flag is off."""


def balanced_json_enabled() -> bool:
    """Default ON (2026-12-19 core fusion); explicit 0/false/no/off
    is the rollback to pre-wire behaviour."""
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
    }


def _require_enabled() -> None:
    if not balanced_json_enabled():
        raise OpenClawBalancedJsonDisabled(
            f"OpenClaw balanced-JSON port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


@dataclass(frozen=True)
class BalancedJsonFragment:
    json: str
    start_index: int
    end_index: int


def _normalize_openers(openers: Iterable[str] | None) -> tuple[str, ...]:
    if openers is None:
        return _OPENERS
    normalized = tuple(openers)
    if not normalized or any(opener not in _OPENERS for opener in normalized):
        raise ValueError("openers must be a non-empty subset of ('{', '[')")
    return normalized


def _is_opening(char: str | None, openers: tuple[str, ...]) -> bool:
    return char in _OPENERS and char in openers


def _extract_at(
    raw: str,
    openers: tuple[str, ...],
    skip_quoted_openers: bool,
    offset: int,
) -> BalancedJsonFragment | None:
    start = offset
    if not skip_quoted_openers:
        while start < len(raw) and not _is_opening(raw[start], openers):
            start += 1
    stack: list[str] = []
    in_string = False
    escaped = False
    for index in range(start, len(raw)):
        char = raw[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif _is_opening(char, openers):
            if not stack:
                start = index
            stack.append(char)
        elif stack and char == ("}" if stack[-1] == "{" else "]"):
            stack.pop()
            if not stack:
                return BalancedJsonFragment(
                    json=raw[start: index + 1],
                    start_index=start,
                    end_index=index,
                )
    return None


def extract_balanced_json_prefix(
    raw: str,
    *,
    openers: Iterable[str] | None = None,
    skip_quoted_openers: bool = False,
) -> BalancedJsonFragment | None:
    _require_enabled()
    return _extract_at(raw, _normalize_openers(openers), skip_quoted_openers, 0)


def extract_balanced_json_fragments(
    raw: str,
    *,
    openers: Iterable[str] | None = None,
    skip_quoted_openers: bool = False,
) -> list[BalancedJsonFragment]:
    _require_enabled()
    normalized = _normalize_openers(openers)
    fragments: list[BalancedJsonFragment] = []
    offset = 0
    while offset < len(raw):
        fragment = _extract_at(raw, normalized, skip_quoted_openers, offset)
        if fragment is None:
            break
        fragments.append(fragment)
        offset = fragment.end_index + 1
    return fragments
