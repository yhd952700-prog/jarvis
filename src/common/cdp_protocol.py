"""CDP protocol knowledge single exit, backed by cdp-use.

cdp-use (MIT, browser-use family) is the sole authority for Chrome
DevTools Protocol method/parameter shapes in Jarvis: its generated
commands modules come from the protocol specification. Callers must
not hand-roll CDP method tables or import cdp_use elsewhere.

This exit is offline knowledge only. It never connects to a browser,
never controls a real Chrome (logged-in or otherwise), and carries
no stealth/anti-detection behaviour: the full browser-use stack is
stealth/heavy and deliberately not taken. Live browser control stays
approval-gated through the existing browser organ. Unknown
domain/method returns None, never a guessed shape.
"""
from __future__ import annotations

import importlib
import re
from typing import Any, Dict, Optional

__all__ = ["check_cdp_method"]

_METHOD_RE = re.compile(r"^([A-Z][A-Za-z0-9]*)\.([a-z][A-Za-z0-9]*)$")


def check_cdp_method(name: object) -> Optional[Dict[str, Any]]:
    if not isinstance(name, str):
        return None
    match = _METHOD_RE.match(name.strip())
    if not match:
        return None
    domain, method = match.groups()
    try:
        commands = importlib.import_module(
            "cdp_use.cdp." + domain.lower() + ".commands")
    except Exception:
        return None
    pascal = method[0].upper() + method[1:]
    params_cls = getattr(commands, pascal + "Parameters", None)
    returns_cls = getattr(commands, pascal + "Returns", None)
    if params_cls is None and returns_cls is None:
        return None
    # Upstream TypedDicts do not reliably split required/optional
    # (probed 2026-12-30: Page.navigate lists frameId as required),
    # so report the parameter names only, never invented optionality.
    params = sorted(getattr(params_cls, "__annotations__", {}) or {})
    return {
        "known": True,
        "domain": domain,
        "method": method,
        "params": params,
        "has_returns": returns_cls is not None,
        "connects_to_browser": False,
    }
