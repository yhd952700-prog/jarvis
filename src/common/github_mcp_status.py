"""GitHub official MCP server single exit (逐面换开源 github-mcp 面).

Winner: github/github-mcp-server (GitHub official, MIT) whole
official set as the pinned Docker image below. The MCP preset
(src/mcp_client/presets.py id=github) previously pointed at the
unpinned image (implicit latest) with no read-only bound; this
exit is the sole authority for the pin + hardening args so the
preset, POC and guards cannot drift apart.

Hardening: GITHUB_READ_ONLY=1 by default (write tools never
exposed until Hughes explicitly re-rulings), token only via
vault-resolved env name, never in args. Whole official usage
proven token-free by scripts/github_mcp_poc.py on the
github-mcp-verify Actions runner (docker stdio initialize +
tools/list; server answers unauthenticated for listing).
Real-token repo/issue/PR reads and any write NOT_VERIFIED:
Hughes connects his own token via the vault. Zero self-built
deleted honestly: no self-built GitHub MCP server existed,
only the preset entry. This exit only reports status; the
server is never executed here.
"""
from __future__ import annotations

from typing import Any

from src.common.policy_value import path_tool_status

__all__ = ["IMAGE", "PINNED_VERSION", "PRESET_ARGS",
           "github_mcp_status"]

PINNED_VERSION = "2.4.2"
IMAGE = ("ghcr.io/github/github-mcp-server:2.4.2@sha256:"
         "ee8e77d5aef64020a222d95900fc91064259dfd683b71db315c"
         "79a618d8eec97")
TOKEN_ENV = "GITHUB_PERSONAL_ACCESS_TOKEN"
# Official docker stdio form, read-only bound, token by env
# name only (value vault-resolved by the execution surface).
PRESET_ARGS = (
    "run", "-i", "--rm",
    "-e", TOKEN_ENV,
    "-e", "GITHUB_READ_ONLY=1",
    IMAGE,
)


def github_mcp_status() -> dict[str, Any]:
    # PATH probe only (docker presence); server never executed.
    return path_tool_status(
        'github-mcp-server', 'MIT', ('docker',),
        'runs_github_mcp',
        'status only; MIT whole official set 2.4.2 digest-'
        'pinned Docker image, read-only by default, token '
        'vault-only, Actions token-free POC only, real-token '
        'reads/writes NOT_VERIFIED, zero self-built deleted',
        pinned_version=PINNED_VERSION)
