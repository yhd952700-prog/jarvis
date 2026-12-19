"""Activepieces piece-http connector (B-20 收编).

Official @activepieces/piece-http 0.13.8 (MIT core; no ee/ code,
no cloud-oauth2, no telemetry) executed for real as a Node
subprocess, only through the connect_apps single channel
(account + ConnectAppsService.authorize + SpaceContext
re-verification + account-coordinate audit). Loopback targets
only. See adapter.py, THIRD_PARTY_NOTICES.md,
SBOM-activepieces.json.
"""

from .adapter import (
    PIECE_NAME, PIECE_VERSION, SERVICE_ID, TOOL_ID,
    ActivepiecesDenied, ActivepiecesPolicyError,
    ActivepiecesRuntimeError, PieceHttpResult, connect_piece_account,
    execute_http_request, runtime_available,
)

__all__ = [
    "PIECE_NAME", "PIECE_VERSION", "SERVICE_ID", "TOOL_ID",
    "ActivepiecesDenied", "ActivepiecesPolicyError",
    "ActivepiecesRuntimeError", "PieceHttpResult",
    "connect_piece_account", "execute_http_request",
    "runtime_available",
]
