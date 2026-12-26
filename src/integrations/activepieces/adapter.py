"""Activepieces piece-http connector (B-20 收编, 2026-12-19).

Real execution path: the official ``@activepieces/piece-http``
package, version-locked to 0.13.8 in ``runtime/package.json``
(+ lockfile), invoked as a Node subprocess (``runtime/runner.cjs``)
which runs the piece's own ``send_request`` action. Nothing here
re-implements HTTP or mocks the piece. MIT core only
(``packages/pieces/core/http``); ``packages/ee`` subscription code
is never used, copied or installed (see THIRD_PARTY_NOTICES.md).

Single channel (POC 直调入口已删):
- Execution only through a connect_apps account
  (``service_id="activepieces-piece-http"``): the account is
  connected via ``ConnectAppsService.connect_local_runtime``
  (runtime probe verifies the locked install; no fake credential
  is stored), and every execution is authorized by
  ``ConnectAppsService.authorize`` (L1 owner / L2 Space ceiling /
  L3 employee tool grant, fail-closed) before any subprocess
  starts. There is no direct-execution entry: authorize is
  called with ``require_permission_center=True``, so a service
  without the permission_center employee-tool authorization
  surface (permission axis + approval tier + sensitive
  always-ask) denies instead of executing.
- Write methods (POST/PUT/PATCH/DELETE) are external sends:
  operation_type ``external_send`` (敏感第六类） always
  requires Hughes approval regardless of approval tier or
  tool-grant policy; the approval is bound to account+tool+
  Space+exact request args and consumed once on retry.
  Unapproved sensitive execution creates/reuses the approval
  request and denies with zero subprocess/network side effects.
- The caller must also present a SpaceContext; it is never
  trusted as-is. Membership is re-resolved server-side via
  ``CompanySpaceStore.resolve_space_context`` and the claimed
  role must match the stored role. Cross-Space, non-member and
  viewer principals are denied (viewer = read-only employee).
- Audit lands on the connect_apps account coordinate
  (``account:<id>`` in the shared ``connection_audit`` table);
  there is no second audit/registry channel.
- Loopback targets only (127.0.0.0/8, ::1, localhost), redirects
  not followed: not an SSRF egress channel. Widening egress is a
  separate ruling.
- No credentials anywhere: auth is hard-wired NONE in the
  runner, credential-bearing headers are rejected, no
  cloud-oauth2 piece is installed.
- Subprocess env is scrubbed to PATH + DO_NOT_TRACK; the
  installed bundle contains no telemetry/cloud-oauth2 paths.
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

SERVICE_ID = "activepieces-piece-http"
TOOL_ID = "activepieces.piece_http.send_request"
PIECE_NAME = "@activepieces/piece-http"
PIECE_VERSION = "0.13.8"
ALLOWED_ROLES = SPACE_WRITE_ROLES  # viewer denied（唯一真相 roles.py）
_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"}
_READ_METHODS = {"GET", "HEAD"}
_CREDENTIAL_HEADERS = {
    "authorization", "cookie", "proxy-authorization", "x-api-key",
    "x-auth-token", "api-key",
}
_RUNTIME_DIR = Path(__file__).resolve().parent / "runtime"


class ActivepiecesDenied(PermissionError):
    """Cross-Space / non-member / viewer / forged context /
    connect_apps authorization denial.

    ``approval_request_id`` is set when the denial is an
    awaiting-approval state (sensitive write / ask_each_time /
    approval tier): the request exists in permission_center,
    nothing executed, retry after approval consumes it once.
    """

    def __init__(self, message: str = "",
                 approval_request_id: Optional[str] = None) -> None:
        super().__init__(message)
        self.approval_request_id = approval_request_id


class ActivepiecesPolicyError(ValueError):
    """Request outside policy (target, headers, ...)."""


class ActivepiecesRuntimeError(RuntimeError):
    """Piece subprocess failed or broke the version lock."""


@dataclass(frozen=True)
class PieceHttpResult:
    status: int
    headers: Dict[str, Any]
    body: Any
    piece: str
    piece_version: str
    space_id: str
    principal_id: str
    account_id: str
    approval_request_id: str = ""


def runtime_available(node_bin: str = "node") -> bool:
    """True when Node and the locked piece install are present."""
    pkg = (_RUNTIME_DIR / "node_modules" / "@activepieces"
           / "piece-http" / "package.json")
    if not shutil.which(node_bin) or not pkg.is_file():
        return False
    try:
        meta = json.loads(pkg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return (meta.get("name") == PIECE_NAME
            and meta.get("version") == PIECE_VERSION)


def connect_piece_account(service: Any, *, owner_principal: str,
                          space_id: Optional[str] = None,
                          company_id: Optional[str] = None,
                          label: str = "",
                          actor: str = "") -> Dict[str, Any]:
    """Create (or reuse) the connect_apps account for this piece
    and connect it as a local runtime. Idempotent per
    (owner, space, label); a revoked/disabled account is not
    resurrected — create a new label instead."""
    label = label or SERVICE_ID
    for account in service.list_accounts(service_id=SERVICE_ID):
        if (account["owner_principal"] == owner_principal
                and (account["space_id"] or None) == (space_id or None)
                and account["label"] == label):
            if account["status"] in ("revoked", "disabled"):
                raise ActivepiecesDenied(
                    f"piece 账号已{account['status']}，请换 label 新建")
            break
    else:
        account = service.create_account(
            SERVICE_ID, label=label, owner_principal=owner_principal,
            space_id=space_id, company_id=company_id,
            actor=actor or owner_principal)
    return service.connect_local_runtime(
        account["account_id"], probe=runtime_available,
        actor=actor or owner_principal)


def _audit(service: Any, account_id: str, action: str, actor: str,
           detail: str) -> None:
    # connect_apps 审计坐标：connection_audit.service_id 存
    # account:<id>，与 ConnectAppsService.audit_log 同一通道。
    service.center.record_audit(
        f"account:{account_id}", action, actor=actor, detail=detail)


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
            "targets loopback only; non-loopback host denied")
    if not ip.is_loopback:
        raise ActivepiecesPolicyError(
            "targets loopback only; non-loopback host denied")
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
                "credential headers are not allowed")
        clean[name] = val
    return clean


def execute_http_request(
    service: Any,
    account_id: str,
    ctx: SpaceContext,
    *,
    store: Any,
    agent_id: str,
    method: str,
    url: str,
    headers: Optional[Dict[str, str]] = None,
    query_params: Optional[Dict[str, Any]] = None,
    json_body: Any = None,
    timeout_s: int = 10,
    node_bin: str = "node",
) -> PieceHttpResult:
    """Run piece-http send_request through the connect_apps
    single channel: Space membership re-verified server-side,
    then ConnectAppsService.authorize (owner/Space/employee
    tool grant + permission_center permission axis/approval
    tier/sensitive always-ask), then policy, then the real
    piece subprocess. Any denial means no subprocess and no
    network hit."""
    actor = str(getattr(ctx, "principal_id", "") or "")
    method = str(method or "").strip().upper()
    approval_request_id = ""
    try:
        if method not in _METHODS:
            raise ActivepiecesPolicyError(f"method not allowed: {method}")
        if not str(agent_id or "").strip():
            raise ActivepiecesDenied("员工 agent_id 必填（工具授权主体）")
        account = service.get_account(account_id)
        if account is None or account["service_id"] != SERVICE_ID:
            raise ActivepiecesDenied("不是 activepieces piece 账号")
        # Server-side re-resolution: claimed Space/role untrusted.
        try:
            verified = store.resolve_space_context(
                ctx.space_id, ctx.principal_id, ALLOWED_ROLES)
        except IsolationError as exc:
            raise ActivepiecesDenied(str(exc)) from exc
        if verified.role != ctx.role:
            raise ActivepiecesDenied("claimed role does not match membership")
        host = _check_target(url)
        clean_headers = _check_headers(headers)
        if json_body is not None and method in _READ_METHODS:
            raise ActivepiecesPolicyError("GET/HEAD carry no body")
        write = method not in _READ_METHODS
        decision = service.authorize(
            account_id, agent_id=agent_id, tool_id=TOOL_ID,
            operation="write" if write else "read",
            space_id=verified.space_id, principal=actor,
            actor=actor, create_approval=True,
            # 写方法 = 对外发送，敏感第六类恒问（任何档位不放行）；
            # 读方法按连接应用读操作走权限轴+档位。
            operation_type="external_send" if write
            else "connected_app_read",
            approval_args={
                "tool_id": TOOL_ID, "account_id": account_id,
                "agent_id": agent_id, "space_id": verified.space_id,
                "method": method, "url": url,
                "headers": clean_headers,
                "query_params": query_params or {},
                "body": json_body},
            require_permission_center=True)
        approval_request_id = str(
            (decision.get("approval_request") or {})
            .get("request_id") or "")
        if not decision["allowed"]:
            raise ActivepiecesDenied(
                f"connect_apps 授权拒绝[{decision.get('level')}]: "
                f"{decision.get('reason')}",
                approval_request_id=approval_request_id or None)
    except (ActivepiecesDenied, ActivepiecesPolicyError) as exc:
        _audit(service, account_id, "piece_http_denied", actor,
               f"space={getattr(ctx, 'space_id', '')} method={method} "
               f"reason={type(exc).__name__}")
        raise

    if not runtime_available(node_bin):
        _audit(service, account_id, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=runtime_missing")
        raise ActivepiecesRuntimeError(
            "piece runtime missing: run npm ci in "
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
            input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=max(1, int(timeout_s)) + 15, cwd=str(_RUNTIME_DIR),
            env=env)
    except subprocess.TimeoutExpired as exc:
        _audit(service, account_id, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=timeout")
        raise ActivepiecesRuntimeError("piece subprocess timed out") from exc

    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    try:
        out = json.loads(lines[-1]) if lines else {}
    except json.JSONDecodeError:
        out = {}
    if proc.returncode != 0 or not out.get("ok"):
        _audit(service, account_id, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=subprocess_error")
        raise ActivepiecesRuntimeError(
            f"piece subprocess failed: {out.get('error') or proc.stderr[-200:]}")
    if out.get("piece") != PIECE_NAME \
            or out.get("pieceVersion") != PIECE_VERSION:
        _audit(service, account_id, "piece_http_failed", actor,
               f"space={verified.space_id} method={method} host={host} "
               f"reason=version_lock")
        raise ActivepiecesRuntimeError("piece version lock violated")

    result = out.get("result") or {}
    # failureMode=continue_all: 4xx/5xx arrive as the piece's
    # failsafe shape {response:{status,body}, request:{...}}.
    if isinstance(result.get("response"), dict) \
            and result["response"].get("status"):
        result = {"status": result["response"]["status"],
                  "headers": result["response"].get("headers") or {},
                  "body": result["response"].get("body")}
    status = int(result.get("status") or 0)
    _audit(service, account_id, "piece_http_executed", actor,
           f"space={verified.space_id} method={method} host={host} "
           f"status={status} piece={PIECE_NAME}@{PIECE_VERSION} "
           f"agent={agent_id} approval={approval_request_id or '-'}")
    return PieceHttpResult(
        status=status, headers=result.get("headers") or {},
        body=result.get("body"), piece=PIECE_NAME,
        piece_version=PIECE_VERSION, space_id=verified.space_id,
        principal_id=verified.principal_id, account_id=account_id,
        approval_request_id=approval_request_id)
