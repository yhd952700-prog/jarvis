// Auth session handling, copied from the shipped wb bundle contract
// (console/assets/api-*.js, programmatic extraction — see the A3 fix
// line evidence for the full transcript):
// - Storage keys: localStorage "jarvis.session" (remembered) or
//   sessionStorage "jarvis.session.tab" (tab-only); the stored value is
//   a JSON session object {token, refreshToken, principal, displayName,
//   scope, permissions, expiresAt, client, isRoot, isOwner,
//   canRotateRecovery}. Last principal is kept at "jarvis.last_principal".
// - Every authenticated request carries BOTH headers:
//   "X-Jarvis-Token: Bearer <token>" and "Authorization: Bearer <token>".
// - Login: POST /v1/auth/login {principal, secret, client}
//   -> {access_token, refresh_token, principal, display_name, scope,
//   permissions, expires_at, client, is_root, is_owner,
//   can_rotate_recovery}.
// - Self-register: POST /v1/accounts/self-register {principal, password,
//   client}. The current backend creates a pending-approval account and
//   returns {account, status, recovery_code, notice} with NO token; the
//   wb bundle also accepts a token/access_token response and then
//   confirms it via GET /v1/auth/me — both shapes are handled here.
// - First owner on a fresh install: POST /v1/accounts/register
//   {principal, password, display_name} (register-root; only open while
//   /v1/auth/config reports registration_open), then a normal login.
// - Refresh: POST /v1/auth/refresh {refresh_token}
//   -> {access_token, refresh_token?, expires_at}.

import type { ClientKind } from "./lib/mode";

export interface Session {
  token: string;
  refreshToken: string | null;
  principal: string;
  displayName: string | null;
  scope: string | null;
  permissions: string[];
  expiresAt: number;
  client: string;
  isRoot: boolean;
  isOwner: boolean;
  canRotateRecovery: boolean;
}

export const SESSION_LOCAL_KEY = "jarvis.session";
export const SESSION_TAB_KEY = "jarvis.session.tab";
export const LAST_PRINCIPAL_KEY = "jarvis.last_principal";
export const TOKEN_HEADER = "X-Jarvis-Token";
// Wave 2（登录接线）：登录的 client 不再硬编码 'web'——用 E0 的
// detectClient()（lib/mode.ts）按实发：桌面壳 'desktop'、窄屏 'mobile'、
// 其余 'web'。selfRegister 不发 client（后端无此字段，E1 已定）。
import { detectClient } from "./lib/mode";
export const CLIENT = "web";
// 前端声明的 client 词表，与网关 src/gateway/auth.py 的 CLIENT_MODES
// ("desktop", "web", "mobile") 保持一致；两侧由
// tests/test_console_single_port.py::TestClientModesAgreeAcrossTheWire 钉死。
// 类型挂 mode.ts 的 ClientKind，值变了先改 ClientKind 再改这里。
export const CLIENT_MODES: readonly ClientKind[] = ['desktop', 'web', 'mobile'];

function parseSession(raw: string | null): Session | null {
  if (!raw) return null;
  try {
    const t = JSON.parse(raw);
    if (!t || typeof t.token !== "string" || !t.token) return null;
    return {
      token: t.token,
      refreshToken: typeof t.refreshToken === "string" ? t.refreshToken : null,
      principal: String(t.principal ?? ""),
      displayName: t.displayName ?? null,
      scope: t.scope ?? null,
      permissions: Array.isArray(t.permissions) ? t.permissions.map(String) : [],
      expiresAt: Number(t.expiresAt ?? 0),
      client: typeof t.client === "string" ? t.client : CLIENT,
      isRoot: t.isRoot === true,
      isOwner: t.isOwner === true || t.isRoot === true,
      canRotateRecovery: t.canRotateRecovery === true,
    };
  } catch {
    return null;
  }
}

export function loadSession(): Session | null {
  let s = parseSession(localStorage.getItem(SESSION_LOCAL_KEY));
  if (!s) s = parseSession(sessionStorage.getItem(SESSION_TAB_KEY));
  if (s && s.expiresAt && s.expiresAt * 1000 <= Date.now()) {
    clearSession();
    return null;
  }
  return s;
}

export function saveSession(s: Session, remember = true): void {
  const raw = JSON.stringify(s);
  if (s.principal) localStorage.setItem(LAST_PRINCIPAL_KEY, s.principal);
  if (remember) {
    localStorage.setItem(SESSION_LOCAL_KEY, raw);
    sessionStorage.removeItem(SESSION_TAB_KEY);
  } else {
    sessionStorage.setItem(SESSION_TAB_KEY, raw);
    localStorage.removeItem(SESSION_LOCAL_KEY);
  }
}

export function clearSession(): void {
  localStorage.removeItem(SESSION_LOCAL_KEY);
  sessionStorage.removeItem(SESSION_TAB_KEY);
}

export function getToken(): string {
  return loadSession()?.token ?? "";
}

export function authHeaders(extra?: HeadersInit): Headers {
  const h = new Headers(extra);
  const token = getToken();
  if (token) {
    h.set(TOKEN_HEADER, `Bearer ${token}`);
    h.set("Authorization", `Bearer ${token}`);
  }
  return h;
}

export class AuthError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function errorMessage(res: Response, fallback: string): Promise<string> {
  try {
    const body = await res.json();
    const detail = body?.detail;
    if (typeof detail === "string" && detail) return detail;
    if (detail && typeof detail === "object" && typeof detail.message === "string") return detail.message;
    if (typeof body?.message === "string" && body.message) return body.message;
  } catch { /* keep fallback */ }
  return fallback;
}

function sessionFromLoginBody(a: any): Session {
  return {
    token: a.access_token,
    refreshToken: a.refresh_token ?? null,
    principal: a.principal,
    displayName: a.display_name ?? null,
    scope: a.scope ?? null,
    permissions: Array.isArray(a.permissions) ? a.permissions : [],
    expiresAt: Number(a.expires_at ?? 0),
    client: typeof a.client === "string" ? a.client : CLIENT,
    isRoot: a.is_root === true,
    isOwner: a.is_owner === true || a.is_root === true,
    canRotateRecovery: a.can_rotate_recovery === true,
  };
}

export async function login(principal: string, secret: string): Promise<Session> {
  const res = await fetch("/v1/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    // Wave 2：client 按 detectClient() 实发（desktop/web/mobile），不再硬编码 'web'。
    body: JSON.stringify({ principal, secret, client: detectClient() }),
  });
  if (!res.ok) {
    throw new AuthError(res.status, await errorMessage(res, "登录未成功，请检查账号和密码后再试。"));
  }
  const body = await res.json();
  const session = sessionFromLoginBody(body);
  saveSession(session, true);
  return session;
}

export async function fetchMe(): Promise<any> {
  const res = await fetch("/v1/auth/me", { headers: authHeaders(), cache: "no-store" });
  if (!res.ok) throw new AuthError(res.status, "登录状态已失效，请重新登录。");
  return res.json();
}

/** Confirm a bare token via /v1/auth/me and store the session (wb flow). */
export async function adoptToken(token: string, refreshToken: string | null = null): Promise<Session> {
  const res = await fetch("/v1/auth/me", {
    headers: { [TOKEN_HEADER]: `Bearer ${token}`, Authorization: `Bearer ${token}` },
    cache: "no-store",
  });
  if (!res.ok) throw new AuthError(res.status, "登录状态已失效，请重新登录。");
  const a = await res.json();
  const session: Session = {
    token,
    refreshToken,
    principal: a.principal ?? "",
    displayName: a.display_name ?? null,
    scope: a.scope ?? null,
    permissions: Array.isArray(a.permissions) ? a.permissions : [],
    expiresAt: Number(a.expires_at ?? 0),
    client: detectClient(),
    isRoot: a.is_root === true,
    isOwner: a.is_owner === true || a.is_root === true,
    canRotateRecovery: a.can_rotate_recovery === true,
  };
  saveSession(session, true);
  return session;
}

export interface SelfRegisterResult {
  session: Session | null;
  notice: string;
  recoveryCode: string;
  status: string;
}

export async function selfRegister(principal: string, password: string): Promise<SelfRegisterResult> {
  const res = await fetch("/v1/accounts/self-register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ principal, password }),
    // 注：不发 client——后端 SelfRegisterRequest 无此字段（E1 §12-2 2-2 重推导
    // 门禁钉死：多余键会被 Pydantic 静默丢弃；client 只在登录时由 LoginRequest 接收）。
  });
  if (!res.ok) {
    throw new AuthError(res.status, await errorMessage(res, "创建账户未成功，请稍后再试。"));
  }
  const a = await res.json();
  const token = a.token || a.access_token || "";
  const recoveryCode = typeof a.recovery_code === "string" ? a.recovery_code : "";
  if (token) {
    const session = await adoptToken(token);
    return { session, notice: a.notice || "", recoveryCode, status: a.status || "active" };
  }
  return {
    session: null,
    notice: a.notice || "注册已提交，请等待批准，批准后即可登录。",
    recoveryCode,
    status: a.status || "pending_approval",
  };
}

export interface RegisterRootResult {
  recoveryCode: string;
  notice: string;
}

/** First-owner bootstrap: register-root, then a normal login. */
export async function registerRoot(principal: string, password: string, displayName?: string): Promise<RegisterRootResult> {
  const res = await fetch("/v1/accounts/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ principal, password, display_name: displayName || undefined }),
  });
  if (!res.ok) {
    throw new AuthError(res.status, await errorMessage(res, "创建本机账号未成功，请稍后再试。"));
  }
  const a = await res.json();
  await login(principal, password);
  return {
    recoveryCode: typeof a.recovery_code === "string" ? a.recovery_code : "",
    notice: a.notice || "",
  };
}

export async function getAuthConfig(): Promise<any | null> {
  try {
    const res = await fetch("/v1/auth/config", { cache: "no-store" });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

/* 离席锁（R7-W1 附录 B 第 383 项）：闲置超时 + 锁屏 + 再认证。 */
export interface IdleLockStatus {
  principal: string;
  idle_timeout_seconds: number;
  enabled: boolean;
  locked: boolean;
  locked_at: number | null;
  locked_reason: string | null;
  last_activity_at: number | null;
  idle_seconds: number | null;
}

export async function getIdleLockStatus(): Promise<IdleLockStatus> {
  const res = await fetch("/v1/auth/idle-lock", { headers: authHeaders(), cache: "no-store" });
  if (!res.ok) throw new AuthError(res.status, await errorMessage(res, "读取离席锁状态未成功。"));
  return res.json();
}

export async function lockNow(): Promise<void> {
  const res = await fetch("/v1/auth/lock", { method: "POST", headers: authHeaders({ "Content-Type": "application/json" }), body: "{}" });
  if (!res.ok) throw new AuthError(res.status, await errorMessage(res, "锁定未成功。"));
}

/** 再认证解锁：成功返回全新令牌对（与登录同等强度：密码 + 可选 TOTP）。 */
export async function unlockSession(secret: string, totpCode?: string): Promise<Session> {
  const res = await fetch("/v1/auth/unlock", {
    method: "POST",
    headers: authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify({ secret, totp_code: totpCode || undefined }),
  });
  if (!res.ok) {
    const msg = await errorMessage(res, "解锁未成功，请检查密码后再试。");
    throw new AuthError(res.status, msg);
  }
  const body = await res.json();
  const session = sessionFromLoginBody(body);
  saveSession(session, true);
  return session;
}

export async function setIdleLockTimeout(seconds: number): Promise<{ idle_timeout_seconds: number; enabled: boolean }> {
  const res = await fetch("/v1/auth/idle-lock/settings", { method: "PUT", headers: authHeaders({ "Content-Type": "application/json" }), body: JSON.stringify({ idle_timeout_seconds: seconds }) });
  if (!res.ok) throw new AuthError(res.status, await errorMessage(res, "保存闲置超时未成功。"));
  return res.json();
}
