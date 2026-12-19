"""Activepieces piece-http POC connector adapter (P0 shard 4).

Real execution path: the official ``@activepieces/piece-http`` package,
version-locked to 0.13.8 in ``runtime/package.json`` (+ lockfile), is
invoked as a Node subprocess (``runtime/runner.cjs``) which runs the
piece's own ``send_request`` action. Nothing here re-implements HTTP
or mocks the piece.

Boundaries (POC scope, deliberate):
- Feature flag default OFF (``JARVIS_ACTIVEPIECES_PIECE_HTTP_ENABLED``);
  flag off = no subprocess, no audit side effect, hard refusal.
- Caller must present a SpaceContext; it is never trusted as-is. The
  membership is re-resolved server-side via
  ``CompanySpaceStore.resolve_space_context`` and the claimed role must
  match the stored role. Cross-Space, non-member and viewer principals
  are denied (viewer = read-only employee).
- Loopback targets only (127.0.0.0/8, ::1, localhost), redirects not
  followed: this POC proves the piece runtime, it is not an SSRF
  egress channel. Widening egress is a separate ruling.
- No credentials anywhere: auth is hard-wired NONE in the runner,
  credential-bearing headers are rejected, no cloud-oauth2 piece is
  installed, and no plaintext secret is stored or audited.
- Audit goes through the existing connector authority
  (``ConnectionCenter.record_audit``); this adapter does not replace
  the connector registry/connection centre and registers nothing.
- Subprocess env is scrubbed to PATH + DO_NOT_TRACK; the installed
  bundle contains no telemetry/cloud-oauth2 code paths (verified by
  string scan in the POC journal).
"""

from __future__ import annotations

import ipaddress
import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from src.company_space import IsolationError, SpaceContext
from src.company_space.roles import SPACE_WRITE_ROLES

ENABLED_ENV = "JARVIS_ACTIVEPIECES_PIECE_HTTP_ENABLED"
SERVICE_ID = "activepieces-piece-http"
PIECE_NAME = "@activepieces/piece-http"
PIECE_VERSION = "0.13.8"
ALLOWED_ROLES = SPACE_WRITE_ROLES  # viewer denied（唯一真相 roles.py）
_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"}
_CREDENTIAL_HEADERS = {
    "authorization", "cookie", "proxy-authorization", "x-api-key",
    "x-auth-token", "api-key",
}
_RUNTIME_DIR = Path(__file__).resolve().parent / "runtime"


class ActivepiecesDisabled(RuntimeError):
    """Raised when the POC flag is off (default)."""


class ActivepiecesDenied(PermissionError):
    """Raised for cross-Space / non-member / viewer / forged context."""


class ActivepiecesPolicyError(ValueError):
    """Raised for requests outside POC policy (target, headers, ...)."""


class ActivepiecesRuntimeError(RuntimeError):
    """Raised when the piece subprocess fails or breaks the lock."""


@dataclass(frozen=True)
class PieceHttpResult:
    status: int
    headers: Dict[str, Any]
    body: Any
    piece: str
    piece_version: str
    space_id: str
    principal_id: str


def piece_http_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() in {
        "1", "true", "yes", "on",
    }


def runtime_available(node_bin: str = "node") -> bool:
    """True when Node and the locked piece install are present."""
    return bool(shutil.which(node_bin)) and (
        _RUNTIME_DIR / "node_modules" / "@activepieces" / "piece-http"
        / "package.json").is_file()


def _audit(audit: Any, action: str, actor: str, detail: str) -> None:
    if audit is None:
        from src.integrations.connection_center import ConnectionCenter
        audit = ConnectionCenter()
    audit.record_audit(SERVICE_ID, action, actor=actor, detail=detail)


def _check_target(url: str) -> str:
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ActivepiecesPolicyError("url must be absolute http(s)")
    if parsed.username or parsed.password:
        raise ActivepiecesPolicyError("url credentials are not allowed")
    host = parsed.hostname.lower()
    if host == "localhost":
        return host
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        raise ActivepiecesPolicyError(
            "POC targets loopback only; non-loopback host denied")
    if not ip.is_loopback:
        raise ActivepiecesPolicyError(
            "POC targets loopback only; non-loopback host denied")
    return host


def _check_headers(headers: Optional[Dict[str, str]]) -> Dict[str, str]:
    clean: Dict[str, str] = {}
    for key, value in (headers or {}).items():
        name = str(key).strip()
        val = str(value)
        if not name or "\r" in name or "\n" in name \
                or "\r" in val or "\n" in val:
            raise ActivepiecesPolicyError("invalid header")
        if name.lower() in _CREDENTIAL_HEADERS:
            raise ActivepiecesPolicyError(
                "credential headers are not allowed in this POC")
        clean[name] = val
    return clean


def execute_http_request(
    ctx: SpaceContext,
    *,
    store: Any,
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    query_params: Optional[Dict[str, Any]] = None,
    json_body: Any = None,
    timeout_s: int = 10,
    audit: Any = None,
    node_bin: str = "node",
) -> PieceHttpResult:
    """Run piece-http send_request under Space/employee checks + audit."""
    if not piece_http_enabled():
        raise ActivepiecesDisabled(
            f"Activepieces piece-http POC is disabled "
            f"(set {ENABLED_ENV}=1 to enable)")
    actor = str(getattr(ctx, "principal_id", "") or "")
    method = str(method or "").strip().upper()
    try:
        if method not in _METHODS:
            raise ActivepiecesPolicyError(f"method not allowed: {method}")
        # Server-side re-resolution: claimed Space/role are not trusted.
        try:
            verified = store.resolve_space_context(
                ctx.space_id, ctx.principal_id, ALLOWED_ROLES)
        except IsolationError as exc:
            raise ActivepiecesDenied(str(exc)) from exc
        if verified.role != ctx.role:
            raise ActivepiecesDenied("claimed role does not match membership")
        host = _check_target(url)
        clean_headers = _check_headers(headers)
        if json_body is not None and method in ("GET", "HEAD"):
            raise ActivepiecesPolicyError("GET/HEAD carry no body")
    except (ActivepiecesDenied, ActivepiecesPolicyError) as exc:
        _audit(audit, "piece_http_denied", actor,
               f"space={getattr(ctx, 'space_id', '')} method={method} "
               f"reason={type(exc).__name__}")
        raise

    if not runtime_available(node_bin):
        _audit(audit, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=runtime_missing")
        raise ActivepiecesRuntimeError(
            "piece runtime missing: run npm install in "
            "src/integrations/activepieces/runtime (locked 0.13.8)")

    payload = {
        "method": method, "url": url, "headers": clean_headers,
        "queryParams": query_params or {}, "body": json_body,
        "timeoutSeconds": max(1, int(timeout_s)),
    }
    env = {"PATH": os.environ.get("PATH", ""), "DO_NOT_TRACK": "1",
           "AP_TELEMETRY_ENABLED": "false", "NODE_NO_WARNINGS": "1"}
    try:
        proc = subprocess.run(
            [node_bin, str(_RUNTIME_DIR / "runner.cjs")],
            input=json.dumps(payload), capture_output=True, text=True,
            timeout=max(1, int(timeout_s)) + 15, cwd=str(_RUNTIME_DIR),
            env=env)
    except subprocess.TimeoutExpired as exc:
        _audit(audit, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=timeout")
        raise ActivepiecesRuntimeError("piece subprocess timed out") from exc

    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    try:
        out = json.loads(lines[-1]) if lines else {}
    except json.JSONDecodeError:
        out = {}
    if proc.returncode != 0 or not out.get("ok"):
        _audit(audit, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=subprocess_error")
        raise ActivepiecesRuntimeError(
            f"piece subprocess failed: {out.get('error') or proc.stderr[-200:]}")
    if out.get("piece") != PIECE_NAME \
            or out.get("pieceVersion") != PIECE_VERSION:
        _audit(audit, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=version_lock")
        raise ActivepiecesRuntimeError("piece version lock violated")

    result = out.get("result") or {}
    # failureMode=continue_all: 4xx/5xx arrive as the piece's failsafe
    # shape {response:{status,body}, request:{...}}; normalize it.
    if isinstance(result.get("response"), dict) \
            and result["response"].get("status"):
        result = {"status": result["response"]["status"],
                  "headers": result["response"].get("headers") or {},
                  "body": result["response"].get("body")}
    status = int(result.get("status") or 0)
    _audit(audit, "piece_http_executed", actor,
           f"space={verified.space_id} method={method} host={host} "
           f"status={status} piece={PIECE_NAME}@{PIECE_VERSION}")
    return PieceHttpResult(
        status=status, headers=result.get("headers") or {},
        body=result.get("body"), piece=PIECE_NAME,
        piece_version=PIECE_VERSION, space_id=verified.space_id,
        principal_id=verified.principal_id)
