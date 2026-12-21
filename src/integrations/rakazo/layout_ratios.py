"""Three-zone shell layout ratios -- adapter over the TS core.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream commit  : 1cf4ae3349e602973d8212eb30edb941a26698b3
Upstream paths   : apps/web/src/pages/Shell.tsx,
                   shell/chat/chat-column.tsx,
                   pages/shell/resizable-side-panel.tsx
                   (paths as registered in the F-line preparation docs;
                   upstream source was NOT checked out or copied -- see
                   THIRD_PARTY_NOTICES.md beside this package)
License          : Apache-2.0 (see THIRD_PARTY_NOTICES.md)
Upstream NOTICE  : present at repository root; attribution retained in
                   THIRD_PARTY_NOTICES.md.

Dual-engine seventy-eighth batch A (2026-12-20): the layout
judgement (feature-flag wordlist, roster-width clamp,
mobile/desktop resolution -- panel leaves the inline row first,
roster collapses second, chat never squeezed below its floor --
and the contract constants) lives ONLY in
``sidecar/src/layout-ratios.ts``; the Python judgement that
lived here was deleted. This module is the adapter: it reads
the flag env value, sends typed facts (flag value as a
code-point sequence, widths as decimal-string int facts with a
kind tag, truthiness booleans -- no employee/session state,
user text or credential crosses IPC) to the core via
``src/dual_engine/layout_ratios.py`` and shapes the verdict
back into :class:`LayoutResolution`. Core unavailable fails
closed: the call raises, never a fabricated layout, no Python
fallback. Caller contracts preserved: ``RakazoLayoutDisabled``
when the flag is off (resolve only; clamp never consulted the
flag), ``ValueError`` with the pre-port messages for invalid
widths, ``panel_width`` omitted takes the contract default
while an explicit non-int (including None) is refused.

Wired into the backend read-only layout-config endpoint
``GET /v1/workbench/layout-config`` (src/gateway/workbench.py);
flag off (explicit 0/false/no/off or any unrecognised value;
garbage never enables) the endpoint returns ``enabled=false``
with null config/layout.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

ENABLED_ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED"


class RakazoLayoutDisabled(RuntimeError):
    """Raised when the Rakazo layout port is used while its flag is off."""


@dataclass(frozen=True)
class LayoutResolution:
    mode: str  # "desktop" | "mobile"
    roster_width: int
    roster_overlay: bool
    panel_width: int
    panel_inline: bool
    panel_overlay: bool
    chat_width: int
    chat_meets_min: bool


class _Omitted:
    """Sentinel distinguishing an omitted panel_width (contract
    default, judged in the TS core) from an explicit None
    (refused, as in the deleted Python judgement)."""


_OMITTED = _Omitted()


def _decimal_of_int(value: int) -> str:
    """int -> decimal string (chunked, past the str(int) digit cap)."""
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    rest = abs(value)
    chunks = []
    while rest:
        rest, chunk = divmod(rest, 10**9)
        chunks.append(chunk)
    head = str(chunks.pop())
    return sign + head + "".join(f"{chunk:09d}" for chunk in reversed(chunks))


def _int_from_decimal(text: str) -> int:
    """Decimal string -> int (chunked, past the int(str) digit cap)."""
    sign = -1 if text.startswith("-") else 1
    digits = text[1:] if sign < 0 else text
    value = 0
    for start in range(0, len(digits), 9):
        part = digits[start:start + 9]
        value = value * 10 ** len(part) + int(part)
    return sign * value


def _width_fact(value: Any) -> dict[str, Any]:
    """Typed IPC fact for a width argument (kind tag + decimal)."""
    if value is _OMITTED:
        return {"kind": "omitted"}
    if value is None:
        return {"kind": "none"}
    if isinstance(value, bool) or not isinstance(value, int):
        return {"kind": "other"}
    return {"kind": "int", "value": _decimal_of_int(int(value))}


def _env_fact() -> list:
    return [ord(ch) for ch in (os.environ.get(ENABLED_ENV) or "")]


def _call(method: str, params: dict[str, Any]) -> dict[str, Any]:
    from src.dual_engine.layout_ratios import (
        GLOBAL_SPACE,
        LayoutRatiosRefusalError,
        default_client,
    )

    try:
        return default_client().call(method, GLOBAL_SPACE, params)
    except LayoutRatiosRefusalError as exc:
        # Preserve the pre-port exception contracts.
        if exc.reason == "disabled":
            raise RakazoLayoutDisabled(str(exc)) from exc
        if exc.reason in (
            "invalid_roster_width",
            "invalid_viewport_width",
            "viewport_not_positive",
            "invalid_panel_width",
            "panel_not_positive",
        ):
            raise ValueError(str(exc)) from exc
        raise


def layout_enabled() -> bool:
    return bool(_call("enabled", {"env": _env_fact()})["enabled"])


def clamp_roster_width(width: int) -> int:
    """Clamp a dragged roster width into the contract range 256-480."""
    verdict = _call("clamp", {"width": _width_fact(width)})
    return _int_from_decimal(str(verdict["width"]))


def layout_config() -> dict[str, Any]:
    """Contract constants, judged single-source in the TS core."""
    return dict(_call("config", {}))


def resolve_layout(
    viewport_width: int,
    *,
    roster_width: int | None = None,
    roster_collapsed: bool = False,
    panel_width: Any = _OMITTED,
    panel_open: bool = True,
) -> LayoutResolution:
    """Resolve three-zone widths for a viewport, per the contract rules.

    Desktop: roster (clamped, or 72 collapsed) + chat + optional inline
    right panel. If the inline panel would push chat below the 320
    hard floor, the panel becomes overlay-only. If chat still cannot
    meet the floor beside an expanded roster, the roster collapses to
    72 before chat is ever squeezed.
    Mobile (< 768): roster and panel are overlays
    (drawer / cover), chat is the full viewport width.
    """
    verdict = _call("resolve", {
        "env": _env_fact(),
        "viewport": _width_fact(viewport_width),
        "roster": _width_fact(roster_width),
        "roster_collapsed_truthy": bool(roster_collapsed),
        "panel": _width_fact(panel_width),
        "panel_open_truthy": bool(panel_open),
    })

    def _panel_state(state: Any) -> Any:
        # Mechanical shaping: "open" is the caller's panel_open
        # value itself (the deleted Python judgement assigned it
        # directly, no bool coercion); "true"/"false" are literal.
        if state == "open":
            return panel_open
        return state == "true"

    return LayoutResolution(
        mode=str(verdict["mode"]),
        roster_width=_int_from_decimal(str(verdict["roster_width"])),
        roster_overlay=bool(verdict["roster_overlay"]),
        panel_width=_int_from_decimal(str(verdict["panel_width"])),
        panel_inline=_panel_state(verdict["panel_inline_state"]),
        panel_overlay=_panel_state(verdict["panel_overlay_state"]),
        chat_width=_int_from_decimal(str(verdict["chat_width"])),
        chat_meets_min=bool(verdict["chat_meets_min"]),
    )
