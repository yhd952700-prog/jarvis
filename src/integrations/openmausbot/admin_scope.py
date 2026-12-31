"""Admin-scope refusal latch, code-level ported for Jarvis.

Provenance
----------
Upstream project : OpenMausBot (milind-soni/OpenMausBot) @ a6a2b8b
Upstream path    : src/lib/admin-scope.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported. The upstream
                   enterprise/ directory was never checked out, read,
                   or copied.)
Copyright header : none in the source file; covered by the repository
                   root LICENSE (Apache-2.0), NOTICE (Copyright 2026
                   Milind Soni and OpenMausBot contributors), and
                   LICENSING.md (enterprise/ carve-out, excluded).
                   The root NOTICE does not mention this file.
License          : Apache-2.0; full text bundled verbatim as
                   LICENSE.txt and upstream NOTICE as NOTICE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Port type: code-level rewrite TypeScript -> Python. Semantics carried
over item by item: a refusal is exactly status 403 plus a string
message containing "lacks the admin scope"; unless_refused asks for a
route until the server refuses it for admin scope, then answers the
refused answer without asking again, per route; any other failure
propagates and is not latched. Modified for Jarvis: feature flag
(default ON since core fusion 2026-12-19; explicit 0/false/no/off or
any unrecognised value disables -- garbage never enables), Python
naming/typing, dict-or-attribute cause reading, reset helper, and a
refusal TTL: upstream latches forever, which in the tray would hide
the approvals queue forever after an admin grant on the same token,
so a latch expires after REFUSAL_TTL_SECONDS and the route is asked
again (still never re-asked inside the TTL). Latch store is bounded.

Wired into the desktop tray approvals-queue polling
(``src/desktop/tray_state.py``, route key includes gateway base URL
and token fingerprint); flag off keeps ask-every-poll behaviour.
"""

from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import os
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

# scope-check: latch bound/judgement sole authority scope_value.
from src.common.scope_value import MAX_LATCHED_ROUTES as _MAX_LATCHED_ROUTES

ENABLED_ENV = "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"

T = TypeVar("T")

REFUSAL_TTL_SECONDS = 60.0
_refused: dict[str, float] = {}


def _monotonic() -> float:
    return time.monotonic()


class OpenMausBotAdminScopeDisabled(RuntimeError):
    """Raised when the admin-scope port is used while flag is off."""


def admin_scope_enabled() -> bool:
    # scope-check-b: shadow enable words read as themselves via the
    # env/bool authority; unset defaults ON, garbage disables.
    value = os.environ.get(ENABLED_ENV)
    if value is None or not value.strip():
        return True
    from src.common.env_parse import truthy_in

    return truthy_in(value, TRUTHY_WORDS)


def _require_enabled() -> None:
    if not admin_scope_enabled():
        raise OpenMausBotAdminScopeDisabled(
            f"OpenMausBot admin-scope port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def _field(cause: object, name: str) -> object:
    # scope-check: evil property / tampered mapping must not crash
    # the predicate or ride its exception text out.
    try:
        if isinstance(cause, dict):
            return cause.get(name)
        return getattr(cause, name, None)
    except Exception:  # noqa: BLE001 - fail-closed predicate
        return None


def lacks_admin_scope(cause: object) -> bool:
    _require_enabled()
    from src.common.scope_value import refusal_fields_match

    return refusal_fields_match(
        _field(cause, "status"), _field(cause, "message"))


async def unless_refused(
    route: str,
    request: Callable[[], Awaitable[T]],
    refused_answer: T,
) -> T:
    """Asks for ``route`` until the server says this session lacks the
    admin scope; from then on answers ``refused_answer`` without asking
    again. (Upstream doc comment, retained.)"""
    _require_enabled()
    # scope-check: route/request/latch shapes judged fail-closed;
    # garbage route never crashes or latches a secret key, tampered
    # expiry never crashes or latches forever (inf).
    from src.common.scope_value import clean_latch_table, route_key_or_none

    judged_route = route_key_or_none(route)
    if judged_route is None:
        raise ValueError("route is not a valid route key")
    if not callable(request):
        raise TypeError("request must be callable")
    global _refused
    now = _monotonic()
    _refused = clean_latch_table(_refused, now=now)
    expiry = _refused.get(judged_route)
    if expiry is not None and expiry > now:
        return refused_answer
    if expiry is not None:
        del _refused[judged_route]
    try:
        pending = request()
    except Exception as cause:
        if not lacks_admin_scope(cause):
            raise
        pending = None
        refused = True
    else:
        refused = False
    if not refused:
        if not hasattr(pending, "__await__"):
            raise TypeError("request must return an awaitable")
        try:
            return await pending
        except Exception as cause:
            if not lacks_admin_scope(cause):
                raise
    if len(_refused) >= _MAX_LATCHED_ROUTES:
        oldest = min(_refused, key=_refused.get)
        del _refused[oldest]
    _refused[judged_route] = _monotonic() + REFUSAL_TTL_SECONDS
    return refused_answer


def reset_refused_routes() -> None:
    """Forget latched refusals. Jarvis test support only; upstream
    resets the module between tests instead.

    Flag-gated like every other entry point in this module (audit fix
    2026-12-17): while the port is disabled there is no latch to reset
    through a public path, so this raises instead of silently
    mutating module state."""
    _require_enabled()
    _refused.clear()
