"""Canonical account-handle validation, adapted for Jarvis from Paperclip.

Provenance
----------
Upstream project : Paperclip (paperclipai/paperclip)
Upstream commit  : 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
Upstream paths   : packages/shared/src/account-handle.ts
                   (packages/shared/src/account-handle.test.ts)
License          : MIT, Copyright (c) 2025 Paperclip AI
                   (full text in LICENSE.txt / THIRD_PARTY_NOTICES.md
                   beside this package)
Upstream NOTICE  : none present at repository root at the pinned commit.

What was ported (behaviour, re-implemented for Jarvis; this is a
TypeScript-to-Python code-level rewrite, not a verbatim copy of the
upstream source, and no upstream code was executed):
  * to_account_handle accepts a raw account identifier only when it can
    safely name both a directory segment and a secret key, returning
    None instead of raising so the caller decides how to fail;
  * the identifier is an identity key, so it is never normalised first
    (no trimming): surrounding whitespace is a rejection, because
    normalising could alias two distinct identifiers onto one handle;
  * rules: non-empty string, no leading/trailing whitespace, matches
    ^[a-zA-Z0-9_.-]+$, at most ACCOUNT_HANDLE_MAX_LENGTH (100) chars
    (the upstream secret-key limit is 120 and the longest caller prefix
    is 11 chars, so 100 leaves headroom), neither "." nor "..", and no
    leading "-" (which would read as a command-line option).

Jarvis adaptations (modification record):
  * JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED defaults ON
    (core-fusion B, 2026-12-19); explicit 0/false/off/no is the
    rollback switch. Wired into Model Hub account handling
    (src/model_hub/service.py: advisory account_handle in the public
    view + handle-safety guard before credential_ref construction).
    Flag off behaviour is byte-identical to pre-wire. Never
    renames/rejects existing accounts: a legacy unsafe id yields
    handle None in the view and is left untouched. The pure
    validator itself always runs; only an explicit enabled=False
    raises PaperclipAccountHandleDisabled.
  * Non-string inputs return None, mirroring the upstream typeof check.
  * No new dependencies (standard library only), no I/O, no DB schema,
    routes, UI, adapters/plugins, or Cloud paths taken.
"""

from __future__ import annotations

import re
from typing import Any
from src.common.policy_value import DOT_SEGMENTS

ENABLED_ENV = "JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED"

ACCOUNT_HANDLE_MAX_LENGTH = 100

# Same character class the upstream secret-key schema allows.
_ACCOUNT_HANDLE_RE = re.compile(r"^[a-zA-Z0-9_.-]+$")


class PaperclipAccountHandleDisabled(RuntimeError):
    """Raised when the Paperclip account-handle port is used while disabled."""


def account_handle_enabled() -> bool:
    """Default ON; explicit 0/false/off/no is the rollback switch."""
    from src.common.env_parse import env_flag
    return env_flag(ENABLED_ENV)


def to_account_handle(
    raw_account_id: Any, *, enabled: bool | None = None
) -> str | None:
    """Return the canonical handle for a raw identifier, or None.

    The value is returned unchanged when accepted; it is never trimmed
    or otherwise normalised (see module docstring for the aliasing risk).
    """
    # account-check-b: only None (env/default) or real True opens
    # the gate; "false"/0/[] garbage previously ran the validator
    # because only literal False was honoured.
    if enabled is not None and enabled is not True:
        raise PaperclipAccountHandleDisabled(
            f"{ENABLED_ENV} gate explicitly closed by caller (enabled=False)"
        )
    if not isinstance(raw_account_id, str) or not raw_account_id:
        return None
    if raw_account_id.strip() != raw_account_id:
        return None
    if not _ACCOUNT_HANDLE_RE.match(raw_account_id):
        return None
    if len(raw_account_id) > ACCOUNT_HANDLE_MAX_LENGTH:
        return None
    if raw_account_id in DOT_SEGMENTS:
        return None
    if raw_account_id.startswith("-"):
        return None
    return raw_account_id
