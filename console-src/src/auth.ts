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
  refreshExpiresAt: number;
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
      refreshExpiresAt: Number(t.refreshExpiresAt ?? 0),
      client: typeof t.client === "string" ? t.client : CLIENT,
      isRoot: t.isRoot === true,
      isOwner: t.isOwner === true || t.isRoot === true,
      canRotateRecovery: t.canRotateRecovery === true,
    };
  } catch {
    return null;
  }
}

export type SessionStorageKind = "local" | "tab";

/** Which store currently holds the session (null when signed out). */
export function sessionStorageKind(): SessionStorageKind | null {
  if (parseSession(localStorage.getItem(SESSION_LOCAL_KEY))) return "local";
  if (parseSession(sessionStorage.getItem(SESSION_TAB_KEY))) return "tab";
  return null;
}

export function loadSession(): Session | null {
  let s = parseSession(localStorage.getItem(SESSION_LOCAL_KEY));
  if (!s) s = parseSession(sessionStorage.getItem(SESSION_TAB_KEY));
  if (!s) return null;
  const now = Date.now();
  const accessExpired = !!s.expiresAt && s.expiresAt * 1000 <= now;
  if (accessExpired) {
    /* P2(a) W4M-9①: access 过期但 refresh 仍在有效期内时保留会话，
       等下一个请求 401 后被动刷新；不设到期前定时器。refresh 已过期
       （或没有 refresh）才清会话回登录。refreshExpiresAt=0 为旧会话
       未记录，按未知处理，交给网关刷新时裁定。 */
    const refreshAlive = !!s.refreshToken &&
      (!s.refreshExpiresAt || s.refreshExpiresAt * 1000 > now);
    if (!refreshAlive) {
      clearSession();
      return null;
    }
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
    refreshExpiresAt: Number(a.refresh_expires_at ?? 0),
    client: typeof a.client === "string" ? a.client : CLIENT,
    isRoot: a.is_root === true,
    isOwner: a.is_owner === true || a.is_root === true,
    canRotateRecovery: a.can_rotate_recovery === true,
  };
}

export async function login(principal: string, secret: string, remember = true): Promise<Session> {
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
  /* W4M-9⑤: 记住我 -> localStorage（7 天 refresh 内跨重启存续）；
     未勾选 -> sessionStorage（仅本标签页，随标签页消亡）。 */
  saveSession(session, remember);
  return session;
}

export async function fetchMe(): Promise<any> {
  const res = await authFetch("/v1/auth/me", { cache: "no-store" });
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
    refreshExpiresAt: 0,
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

/* ================= P2(a) 自动刷新（Wave 5，裁定 W4M-9） =================
   ① 只被动不主动：请求回 401 后刷新一次、原请求重试一次；不设
      到期前定时刷新。
   ② 成功静默、失败可见；③ 网关拒绝刷新（401/403 等）清会话并
      派发 jarvis:auth-expired 回登录。网络层失败（无响应）不清
      会话：瞬时断网不注销 7 天会话，原请求报错可见，下次 401
      再试刷新。
   ④ 离席锁定时绝不刷新：locked 标志由 jarvis:session-locked
      事件与 App 锁状态同步；解锁（unlockSession 成功）清位，
      之后走正常 401→刷新路径。
   ⑤ 记住我与仅本标签页同等续期逻辑，刷新回写保持原存储类型，
      寿命随存储类型（local 跨重启 / tab 随标签页消亡）。
   并发 401 合并为单飞刷新（网关 refresh 轮换作废旧令牌，并行
   刷新会互相作废）；令牌已被并发刷新换新时直接重试不重复刷。 */

let sessionLocked = false;
export function setSessionLocked(locked: boolean): void {
  sessionLocked = locked;
}
export function isSessionLocked(): boolean {
  return sessionLocked;
}
if (typeof addEventListener === "function") {
  addEventListener("jarvis:session-locked", () => { sessionLocked = true; });
}

export const AUTH_EXPIRED_EVENT = "jarvis:auth-expired";

function expireSession(): void {
  clearSession();
  try { dispatchEvent(new CustomEvent(AUTH_EXPIRED_EVENT)); } catch { /* 非浏览器环境 */ }
}

let refreshInFlight: Promise<Session> | null = null;

/** 单飞刷新：并发调用共享同一次 POST /v1/auth/refresh。 */
export function refreshSession(): Promise<Session> {
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = (async (): Promise<Session> => {
    if (sessionLocked) {
      throw new AuthError(423, "会话已锁定，请重新认证后继续。");
    }
    const current = loadSession();
    if (!current?.refreshToken) {
      expireSession();
      throw new AuthError(401, "登录状态已失效，请重新登录。");
    }
    const kind = sessionStorageKind();
    let res: Response;
    try {
      res = await fetch("/v1/auth/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ refresh_token: current.refreshToken }),
      });
    } catch (e) {
      /* 网络层失败：不清会话、不回登录（见上 ③ 分型）。 */
      throw e;
    }
    if (!res.ok) {
      expireSession();
      throw new AuthError(res.status, "登录状态已失效，请重新登录。");
    }
    const body = await res.json();
    if (!body?.access_token) {
      expireSession();
      throw new AuthError(401, "登录状态已失效，请重新登录。");
    }
    const next: Session = {
      ...current,
      token: body.access_token,
      refreshToken: body.refresh_token ?? current.refreshToken,
      expiresAt: Number(body.expires_at ?? current.expiresAt),
      refreshExpiresAt: Number(body.refresh_expires_at ?? current.refreshExpiresAt),
    };
    saveSession(next, kind !== "tab");
    return next;
  })();
  const clear = () => { refreshInFlight = null; };
  refreshInFlight.then(clear, clear);
  return refreshInFlight;
}

/* 这些端点的 401 是凭据本身的问题，绝不触发刷新（防循环）。 */
const NO_REFRESH_PATHS = [
  "/v1/auth/login", "/v1/auth/refresh", "/v1/auth/unlock",
  "/v1/accounts/register", "/v1/accounts/self-register",
];

function requestPath(input: RequestInfo | URL): string {
  const raw = typeof input === "string" ? input
    : input instanceof URL ? input.pathname : input.url;
  try { return new URL(raw, location.origin).pathname; } catch { return raw; }
}

/**
 * 带鉴权的 fetch 单一入口：自动带双头；401 被动刷新一次并重试
 * 原请求恰好一次；423 SESSION_LOCKED 派发锁屏事件（原 api.ts
 * 行为上移至此，全站一致）。锁定时绝不刷新。
 */
export async function authFetch(input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> {
  const path = requestPath(input);
  const doFetch = () => fetch(input, {
    credentials: "include",
    ...init,
    headers: authHeaders(init.headers),
  });
  const tokenAtStart = getToken();
  let res = await doFetch();
  if (res.status === 423) {
    let code = "";
    try { code = (await res.clone().json())?.code || (await res.clone().json())?.detail?.code || ""; } catch { /* keep */ }
    if (code === "SESSION_LOCKED") {
      sessionLocked = true;
      try { dispatchEvent(new CustomEvent("jarvis:session-locked")); } catch { /* 非浏览器环境 */ }
    }
    return res;
  }
  if (res.status !== 401 || NO_REFRESH_PATHS.includes(path) || sessionLocked) {
    return res;
  }
  if (!loadSession()?.refreshToken) {
    expireSession();
    return res;
  }
  /* 并发请求已把令牌换新：直接用新令牌重试，不重复刷新。 */
  if (getToken() && getToken() !== tokenAtStart) {
    res = await doFetch();
    if (res.status === 401) expireSession();
    return res;
  }
  try {
    await refreshSession();
  } catch {
    /* 刷新被网关拒绝时 refreshSession 已清会话并派发回登录；
       网络失败保留会话。两种情况都把原 401 交回调用方。 */
    return res;
  }
  res = await doFetch();
  if (res.status === 401) expireSession();
  return res;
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
  /* 解锁回写保持原存储类型：仅本标签页会话不得被解锁升级为持久。 */
  saveSession(session, sessionStorageKind() !== "tab");
  setSessionLocked(false);
  return session;
}

export async function setIdleLockTimeout(seconds: number): Promise<{ idle_timeout_seconds: number; enabled: boolean }> {
  const res = await fetch("/v1/auth/idle-lock/settings", { method: "PUT", headers: authHeaders({ "Content-Type": "application/json" }), body: JSON.stringify({ idle_timeout_seconds: seconds }) });
  if (!res.ok) throw new AuthError(res.status, await errorMessage(res, "保存闲置超时未成功。"));
  return res.json();
}
