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
(default OFF), Python naming/typing, dict-or-attribute cause reading
(JS Object(cause) property access), and reset_refused_routes() for
tests (upstream tests reset the module instead).

Wired (five-upstream line B) into the desktop tray internal API
client (``src/desktop/tray_state.py`` approvals-queue polling)
behind the same default-OFF flag; flag off keeps the legacy
ask-every-poll behaviour unchanged.
"""

from __future__ import annotations

import os
from collections.abc import Awaitable, Callable
from typing import TypeVar

ENABLED_ENV = "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"

T = TypeVar("T")

_refused: set[str] = set()


class OpenMausBotAdminScopeDisabled(RuntimeError):
    """Raised when the admin-scope port is used while flag is off."""


def admin_scope_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_enabled() -> None:
    if not admin_scope_enabled():
        raise OpenMausBotAdminScopeDisabled(
            f"OpenMausBot admin-scope port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def _field(cause: object, name: str) -> object:
    if isinstance(cause, dict):
        return cause.get(name)
    return getattr(cause, name, None)


def lacks_admin_scope(cause: object) -> bool:
    _require_enabled()
    message = _field(cause, "message")
    return (
        _field(cause, "status") == 403
        and isinstance(message, str)
        and "lacks the admin scope" in message
    )


async def unless_refused(
    route: str,
    request: Callable[[], Awaitable[T]],
    refused_answer: T,
) -> T:
    """Asks for ``route`` until the server says this session lacks the
    admin scope; from then on answers ``refused_answer`` without asking
    again. (Upstream doc comment, retained.)"""
    _require_enabled()
    if route in _refused:
        return refused_answer
    try:
        return await request()
    except Exception as cause:
        if not lacks_admin_scope(cause):
            raise
        _refused.add(route)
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
