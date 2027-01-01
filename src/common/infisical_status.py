"""Infisical secrets face single exit (SBOM winner batch 2).

Winner: Infisical v0.167.32 (Infisical/infisical, MIT Expat
outside ee/; ee/ enterprise licence never enabled, no
LICENSE_KEY) whole official set: official Docker image
infisical/infisical digest pin + PostgreSQL + Redis per
the official docker-compose.prod.yml form. Actions POC
(scripts/infisical_poc.py) runs that stack on the runner
with generated ENCRYPTION_KEY/AUTH_SECRET and asserts the
backend answers; no account, project or secret is created.
Jarvis shipped secret authority stays the local vault
(secret_value judged_secret_sync: outbound sync always
asks); Infisical is a second secrets authority until Hughes
rules wiring, so status only, never executed here, no
secret read or synced. Zero self-built deleted honestly:
no self-built secrets server existed to delete. Real
account/project/secret injection NOT_VERIFIED.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["IMAGE", "PINNED_VERSION", "infisical_status"]

PINNED_VERSION = "v0.167.32"
IMAGE = ("infisical/infisical:v0.167.32@sha256:"
         "d557edb65d346e072f7ce5e75692a60482438dd9d11b9398c3d6be6c5c470336")


def infisical_status() -> dict[str, Any]:
    # PATH probe only (docker presence); server never executed.
    return path_tool_status(
        'infisical', 'MIT', ('docker',),
        'runs_infisical',
        'status only; MIT core whole official image '
        'v0.167.32 digest pin + PostgreSQL + Redis, ee/ '
        'never enabled, Actions stack POC only, no account '
        'or secret connected, real injection NOT_VERIFIED, '
        'zero self-built deleted',
        pinned_version=PINNED_VERSION)
