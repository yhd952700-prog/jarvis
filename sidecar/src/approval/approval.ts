// JARVIS dual-engine approval layer (not upstream code).
//
// Hughes dual-engine ruling (2026-12-19): Space/approval are guarded by
// BOTH engines. Python validates company/space/bot, the per-Space
// desktop switch (default off) and the always-ask kinds before calling;
// this sidecar independently re-validates the same fields on every
// request. Either engine refusing means refusal. The always-ask set
// mirrors src/computer/guard.py ALWAYS_ASK_KINDS exactly (purchase /
// login-fill / sudo / host-access are never automated); a test on each
// side pins the set so the mirror cannot drift silently. Space fields
// are an interface layer over the ported core (Hughes: core first,
// Space after) -- they gate requests, they never trim upstream logic.

export const ALWAYS_ASK_KINDS: ReadonlySet<string> = new Set([
  "purchase", "checkout", "payment", "login_fill", "credential_fill",
  "sudo", "host_access", "host_device_access", "cross_space_access",
]);

// Single copy of the local-desktop kind list lives in computer-lease.ts
// (converged 2026-12-19: the backend-five3 sidecar carried a duplicate).
import { LOCAL_DESKTOP_BACKEND_KINDS as LOCAL_DESKTOP_KIND_LIST } from "../computer-lease.ts";

export const LOCAL_DESKTOP_BACKEND_KINDS: ReadonlySet<string> = new Set(
  LOCAL_DESKTOP_KIND_LIST,
);

export interface SpaceContext {
  companyId?: unknown;
  spaceId?: unknown;
  botId?: unknown;
  /** The Space the persisted lease row belongs to (Python truth). */
  leaseSpaceId?: unknown;
  leaseCompanyId?: unknown;
  leaseBotId?: unknown;
  backendKind?: unknown;
  /** Per-Space desktop switch as read from the Python registry. */
  spaceDesktopEnabled?: unknown;
  /** Action kind, when the request is an action rather than a transition. */
  kind?: unknown;
}

export interface ApprovalVerdict {
  allowed: boolean;
  reason?: string;
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

export function isAlwaysAsk(kind: unknown): boolean {
  return ALWAYS_ASK_KINDS.has(text(kind).toLowerCase());
}

/** Independent re-validation of the Python-side checks. Fail-closed on
 * every missing/mismatched field. */
export function validateSpaceContext(ctx: SpaceContext): ApprovalVerdict {
  const spaceId = text(ctx.spaceId);
  if (!spaceId) return { allowed: false, reason: "space_missing" };
  if (!text(ctx.companyId)) return { allowed: false, reason: "company_missing" };
  if (!text(ctx.botId)) return { allowed: false, reason: "bot_missing" };
  const leaseSpaceId = text(ctx.leaseSpaceId);
  if (leaseSpaceId && leaseSpaceId !== spaceId) {
    return { allowed: false, reason: "cross_space" };
  }
  const leaseCompanyId = text(ctx.leaseCompanyId);
  if (leaseCompanyId && leaseCompanyId !== text(ctx.companyId)) {
    return { allowed: false, reason: "cross_space" };
  }
  const leaseBotId = text(ctx.leaseBotId);
  if (leaseBotId && leaseBotId !== text(ctx.botId)) {
    return { allowed: false, reason: "not_lease_holder" };
  }
  const kind = text(ctx.backendKind).toLowerCase();
  if (LOCAL_DESKTOP_BACKEND_KINDS.has(kind) && ctx.spaceDesktopEnabled !== true) {
    return { allowed: false, reason: "space_desktop_disabled" };
  }
  if (isAlwaysAsk(ctx.kind)) {
    return { allowed: false, reason: "always_ask" };
  }
  return { allowed: true };
}
