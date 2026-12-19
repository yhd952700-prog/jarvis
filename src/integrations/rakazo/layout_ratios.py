"""Three-zone shell layout ratio resolver, design-ported for Jarvis.

Provenance
----------
Upstream project : Rakazo (elie222/rakazo)
Upstream paths   : apps/web/src/pages/Shell.tsx,
                   shell/chat/chat-column.tsx,
                   pages/shell/resizable-side-panel.tsx
                   (paths as registered in the F-line preparation docs;
                   upstream source was NOT checked out or copied -- see
                   THIRD_PARTY_NOTICES.md beside this package)
License          : Apache-2.0 (see THIRD_PARTY_NOTICES.md)
Upstream NOTICE  : present at repository root; attribution retained in
                   THIRD_PARTY_NOTICES.md.

What was ported (design / contract, re-implemented for Jarvis; no
upstream code copied verbatim and no upstream code executed):
  * layout ratio rules from the F-line Rakazo contract module 1:
    roster default 316, draggable 256-480, collapsed 72; right panel
    default 384; chat column minimum width 320 as a hard floor;
  * when space is insufficient the right panel leaves the inline row
    first (overlay presentation) -- the chat column is never squeezed
    below its floor and controls never overlap;
  * narrow viewports use overlay presentation for roster and panel
    (mobile drawer), chat takes the full viewport width.

Jarvis adaptation: pure presentation arithmetic only. It holds no
employee/session state and emits no business events. Wired into the
backend read-only layout-config endpoint
``GET /v1/workbench/layout-config`` (src/gateway/workbench.py);
the ui2-workbench frontend is untouched (not yet consuming it --
default ON since core fusion 2026-12-19 means the backend contract
is live, not that the UI layout changed). Flag off (explicit
0/false/no/off or any unrecognised value; garbage never enables)
the endpoint returns ``enabled=false`` with null config/layout.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

ENABLED_ENV = "JARVIS_RAKAZO_LAYOUT_ENABLED"

ROSTER_DEFAULT_WIDTH = 316
ROSTER_MIN_WIDTH = 256
ROSTER_MAX_WIDTH = 480
ROSTER_COLLAPSED_WIDTH = 72
PANEL_DEFAULT_WIDTH = 384
CHAT_MIN_WIDTH = 320
# Jarvis-side breakpoint: below this the shell is the mobile layout
# (own drawer/routes), never a squeezed desktop layout.
MOBILE_BREAKPOINT = 768


class RakazoLayoutDisabled(RuntimeError):
    """Raised when the Rakazo layout port is used while its flag is off."""


def layout_enabled() -> bool:
    value = (os.environ.get(ENABLED_ENV) or "").strip().lower()
    return value in {"", "1", "true", "yes", "on"}


def _require_enabled() -> None:
    if not layout_enabled():
        raise RakazoLayoutDisabled(
            f"Rakazo layout port is disabled (set {ENABLED_ENV}=1 to enable)"
        )


def clamp_roster_width(width: int) -> int:
    """Clamp a dragged roster width into the contract range 256-480."""
    if not isinstance(width, int) or isinstance(width, bool):
        raise ValueError("roster width must be an integer number of pixels")
    return max(ROSTER_MIN_WIDTH, min(ROSTER_MAX_WIDTH, width))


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


def resolve_layout(
    viewport_width: int,
    *,
    roster_width: int | None = None,
    roster_collapsed: bool = False,
    panel_width: int = PANEL_DEFAULT_WIDTH,
    panel_open: bool = True,
) -> LayoutResolution:
    """Resolve three-zone widths for a viewport, per the contract rules.

    Desktop: roster (clamped, or 72 collapsed) + chat + optional inline
    right panel. If the inline panel would push chat below the 320
    hard floor, the panel becomes overlay-only. If chat still cannot
    meet the floor beside an expanded roster, the roster collapses to
    72 before chat is ever squeezed.
    Mobile (< MOBILE_BREAKPOINT): roster and panel are overlays
    (drawer / cover), chat is the full viewport width.
    """
    _require_enabled()
    if not isinstance(viewport_width, int) or isinstance(viewport_width, bool):
        raise ValueError("viewport width must be an integer number of pixels")
    if viewport_width <= 0:
        raise ValueError("viewport width must be positive")
    if not isinstance(panel_width, int) or isinstance(panel_width, bool):
        raise ValueError("panel width must be an integer number of pixels")
    if panel_width <= 0:
        raise ValueError("panel width must be positive")

    if viewport_width < MOBILE_BREAKPOINT:
        return LayoutResolution(
            mode="mobile",
            roster_width=min(
                ROSTER_COLLAPSED_WIDTH if roster_collapsed else ROSTER_DEFAULT_WIDTH,
                viewport_width,
            ),
            roster_overlay=True,
            panel_width=min(panel_width, viewport_width),
            panel_inline=False,
            panel_overlay=panel_open,
            chat_width=viewport_width,
            chat_meets_min=viewport_width >= CHAT_MIN_WIDTH,
        )

    roster = (
        ROSTER_COLLAPSED_WIDTH
        if roster_collapsed
        else clamp_roster_width(
            ROSTER_DEFAULT_WIDTH if roster_width is None else roster_width
        )
    )
    panel_inline = panel_open
    chat = viewport_width - roster - (panel_width if panel_inline else 0)
    if panel_inline and chat < CHAT_MIN_WIDTH:
        # Right panel leaves the inline row first; chat keeps its floor.
        panel_inline = False
        chat = viewport_width - roster
    if chat < CHAT_MIN_WIDTH and roster > ROSTER_COLLAPSED_WIDTH:
        # Then the roster collapses before chat is squeezed.
        roster = ROSTER_COLLAPSED_WIDTH
        chat = viewport_width - roster
    return LayoutResolution(
        mode="desktop",
        roster_width=roster,
        roster_overlay=False,
        panel_width=panel_width,
        panel_inline=panel_inline,
        panel_overlay=panel_open and not panel_inline,
        chat_width=chat,
        chat_meets_min=chat >= CHAT_MIN_WIDTH,
    )
