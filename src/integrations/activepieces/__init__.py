"""Activepieces piece-http POC (P0 shard 4, flag default OFF).

Official @activepieces/piece-http 0.13.8 (MIT CE side; no ee/ code,
no cloud-oauth2, no telemetry) executed for real as a Node subprocess
behind JARVIS SpaceContext/employee checks and ConnectionCenter
record_audit. Loopback targets only; does not replace the existing
connector authority. See adapter.py, THIRD_PARTY_NOTICES.md,
SBOM-activepieces.json.
"""

from .adapter import (
    ENABLED_ENV, PIECE_NAME, PIECE_VERSION, SERVICE_ID,
    ActivepiecesDenied, ActivepiecesDisabled, ActivepiecesPolicyError,
    ActivepiecesRuntimeError, PieceHttpResult, execute_http_request,
    piece_http_enabled, runtime_available,
)

__all__ = [
    "ENABLED_ENV", "PIECE_NAME", "PIECE_VERSION", "SERVICE_ID",
    "ActivepiecesDenied", "ActivepiecesDisabled",
    "ActivepiecesPolicyError", "ActivepiecesRuntimeError",
    "PieceHttpResult", "execute_http_request", "piece_http_enabled",
    "runtime_available",
]
