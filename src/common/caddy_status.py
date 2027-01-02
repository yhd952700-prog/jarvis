"""caddy status single exit (SBOM batch 31).

caddy v2.11.9 (caddyserver/caddy, Apache-2.0 verbatim
LICENSE in the official linux amd64 tarball, Apache
License Version 2.0 January 2004; tarball sha256 pinned
in scripts/astryx_caddy_poc.py; no paid edition, xcaddy
floating plugin builds never taken) is proven whole in
the batch 31 Actions POC (version, list-modules,
Caddyfile adapt to JSON, validate, loopback run with
respond + reverse_proxy to a local backend, bad config
fail-closed, admin off, auto_https off in fixture).
Division: proxy_value.judged_https_site_exposure stays
sole shipped HTTPS-exposure judgement and the shipped
gateway stays sole server authority -- caddy is a queue
class-2 pinned preset only, not bundled, no second
server/proxy authority, real TLS/ACME/public exposure
NOT_VERIFIED. This exit only reports status; it never
runs caddy. Installing it and any real exposure needs
Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["caddy_status"]


def caddy_status() -> Dict[str, Any]:
    return cli_tool_status(
        'caddy', 'Apache-2.0', '2.11.9', 'caddy',
        'status only; HTTPS server preset, proxy_value '
        'stays sole exposure judgement, shipped gateway '
        'stays sole server authority, real exposure needs '
        'Hughes approval')
