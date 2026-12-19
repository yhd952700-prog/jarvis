/**
 * JARVIS dual-engine TS core: computer execution-lease decisions.
 *
 * This module is the SINGLE authority for lease decisions (fence, expiry,
 * claim, renewal, heldBy, acquire/action/transition/wake/idle verdicts).
 * Python (src/computer/lease.py) owns only registration/persistence and
 * the calling surface: it passes row snapshots in, persists the verdict
 * returned here, and must fail closed when this core is unreachable —
 * there is no Python fallback decision path (dual-truth is forbidden).
 *
 * Attribution (Apache License 2.0):
 * Adapted from Rakazo, commit 1cf4ae3349e602973d8212eb30edb941a26698b3,
 * file packages/adapters/src/computers/computer-execution-lease.ts:
 * EXECUTION_LEASE_MS / BOOT_CLAIM_STALE_MS, isAbandonedLifecycleClaim,
 * isLiveSuspending, heldByNobodyElse, hasForeignExecutionLease,
 * acquire fence semantics (create fence=1, reclaim increments fence,
 * foreign live lease = busy, booting/suspending claim younger than one
 * TTL is not stealable), renew-only-while-live, release keeps an expired
 * tombstone so the fence is never reset. Prisma queries are re-expressed
 * as pure functions over caller-supplied snapshots; no Prisma/Postgres.
 * License: https://www.apache.org/licenses/LICENSE-2.0
 * NOTICE/SBOM registration: root NOTICE.md (Rakazo sidecar entry) and
 * compliance/DUAL-ENGINE-SBOM.json (rakazo component).
 *
 * JARVIS adaptations (not upstream, moved here from the deleted Python
 * decision rules so exactly one copy exists): every registry verdict
 * requires space_id and refuses cross-Space rows; one Bot holds one live
 * lease by default and takeover/second computer needs explicit switch;
 * quarantined/replaced machines cannot be acquired or woken; local
 * desktop backend kinds need the per-Space switch (the switch row itself
 * is persistence, read by Python and passed in as a fact); the registry
 * lifecycle graph below (incl. terminal "replaced") is stricter than the
 * upstream recovery graph in computer-recovery.ts, which decides what
 * recovery may produce — this graph decides what the registry may store.
 *
 * Verdicts are values, not throws: { allowed: true, ... } or
 * { allowed: false, reason, message } with the stable reason strings the
 * Python LeaseError surface has always carried. Erasable-syntax TS only.
 */

// ---------------------------------------------------------------------------
// Upstream constants/predicates (computer-execution-lease.ts).
// ---------------------------------------------------------------------------

import { DEFAULT_SANDBOX_IDLE_MS, decideIdleSweep as idleSweepIds } from "./computer-idle.ts";

export { ClientError, ComputerBusyError, COMPUTER_BUSY_ERROR } from "./computer-errors.ts";

export const EXECUTION_LEASE_MS = 5 * 60_000;
/**
 * Dedicated / lease-less boots never write an execution-lease row, so this
 * stamp age is the lower bound before reclaim may treat a lease-less claim
 * as abandoned. Slow dedicated boots past this window stay protected while
 * their run worker lease still heartbeats.
 */
export const BOOT_CLAIM_STALE_MS = EXECUTION_LEASE_MS;
/** Idle reclaim default: single source is the Rakazo idle core
 * (computer-idle.ts DEFAULT_SANDBOX_IDLE_MS, upstream 10 minutes). */

/**
 * Booting and suspending claims newer than an execution-lease TTL are live.
 * Older ones are abandoned: the worker died mid-transition. Missing stamps
 * fail closed (treated as live).
 */
export function isAbandonedLifecycleClaim(
  updatedAt: Date | null | undefined,
  now: number = Date.now(),
): boolean {
  return updatedAt instanceof Date && now - updatedAt.getTime() >= BOOT_CLAIM_STALE_MS;
}

export function isLiveSuspending(computer: { state: string; updatedAt?: Date | null }): boolean {
  return computer.state === "suspending" && !isAbandonedLifecycleClaim(computer.updatedAt);
}

export interface ExecutionLeaseSnapshot {
  space_id: string;
  computerId: string;
  botId: string;
  runId: string;
  fence: number;
  expiresAtMs: number;
}

/** Pure form of upstream hasForeignExecutionLease (expiresAt > now, other bot). */
export function hasForeignExecutionLease(
  leases: readonly ExecutionLeaseSnapshot[],
  query: { space_id: string; computerId: string; botId: string; nowMs: number },
): boolean {
  assertLeaseSpaces(leases, query.space_id, query.computerId);
  return leases.some(
    (lease) =>
      lease.computerId === query.computerId &&
      lease.botId !== query.botId &&
      lease.expiresAtMs > query.nowMs,
  );
}

/**
 * Pure form of upstream heldByNobodyElse: no live lease on this computer
 * except possibly our own (runId + fence). A lease that merely expired
 * without being taken still passes.
 */
export function heldByNobodyElse(
  leases: readonly ExecutionLeaseSnapshot[],
  own: { runId: string; fence: number } | null,
  query: { space_id: string; computerId: string; nowMs: number },
): boolean {
  assertLeaseSpaces(leases, query.space_id, query.computerId);
  return !leases.some(
    (lease) =>
      lease.computerId === query.computerId &&
      lease.expiresAtMs > query.nowMs &&
      !(own && lease.runId === own.runId && lease.fence === own.fence),
  );
}

/**
 * Pure form of renewComputerExecutionLease / hold...ForTakeover: renewal
 * only lands while the lease is still live; null = already expired, must
 * not be resurrected.
 */
export function leaseRenewalExpiry(
  lease: ExecutionLeaseSnapshot,
  nowMs: number,
  holdForTakeover: boolean = false,
): number | null {
  if (lease.expiresAtMs <= nowMs) return null;
  return nowMs + (holdForTakeover ? 24 * 60 * 60_000 : EXECUTION_LEASE_MS);
}

/**
 * Pure form of releaseComputerExecutionLease: keep the row as an expired
 * tombstone so the next acquire increments its fence; deleting it would
 * reset the fence to 1 and let a stale holder look current.
 */
export function releasedLease(
  lease: ExecutionLeaseSnapshot,
  nowMs: number,
): ExecutionLeaseSnapshot {
  return { ...lease, expiresAtMs: Math.min(lease.expiresAtMs, nowMs) };
}

/** Upstream acquire fence: create starts at 1, every reclaim increments. */
export function nextFence(existingFence: number | null | undefined): number {
  return existingFence == null ? 1 : existingFence + 1;
}

// ---------------------------------------------------------------------------
// Space guard errors (shared with computer-recovery.ts).
// ---------------------------------------------------------------------------

export class MissingSpaceError extends Error {
  constructor(message: string = "space_id is required") {
    super(message);
    this.name = "MissingSpaceError";
  }
}

export class CrossSpaceError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "CrossSpaceError";
  }
}

export function requireSpaceId(spaceId: unknown): string {
  if (typeof spaceId !== "string" || spaceId.trim() === "") {
    throw new MissingSpaceError();
  }
  return spaceId;
}

export function assertSameSpace(
  expectedSpaceId: string,
  actualSpaceId: unknown,
  what: string,
): void {
  const expected = requireSpaceId(expectedSpaceId);
  if (actualSpaceId !== undefined && actualSpaceId !== null && actualSpaceId !== expected) {
    throw new CrossSpaceError(
      `${what} belongs to space ${String(actualSpaceId)}, not ${expected}; cross-Space computer transfer refused`,
    );
  }
}

function assertLeaseSpaces(
  leases: readonly ExecutionLeaseSnapshot[],
  spaceId: string,
  computerId: string,
): void {
  const expected = requireSpaceId(spaceId);
  for (const lease of leases) {
    if (lease.computerId === computerId && lease.space_id !== expected) {
      throw new CrossSpaceError(
        `lease on computer ${computerId} belongs to space ${lease.space_id}, not ${expected}; cross-Space computer transfer refused`,
      );
    }
  }
}

// ---------------------------------------------------------------------------
// Registry verdicts. Snapshot = one computer_leases row as Python stored it.
// ---------------------------------------------------------------------------

export type LeaseState =
  | "stopped"
  | "booting"
  | "running"
  | "suspending"
  | "suspended"
  | "error"
  | "quarantined"
  | "replaced";

/** Legal registry lifecycle transitions; anything else is denied. */
export const LEASE_TRANSITIONS: Record<LeaseState, readonly LeaseState[]> = {
  stopped: ["booting", "replaced"],
  booting: ["running", "error", "quarantined", "stopped"],
  running: ["suspending", "suspended", "stopped", "error", "quarantined", "replaced"],
  suspending: ["suspended", "running", "error", "quarantined"],
  suspended: ["booting", "stopped", "replaced", "quarantined"],
  error: ["booting", "stopped", "quarantined", "replaced"],
  quarantined: ["replaced", "stopped"],
  replaced: [],
};

/** States in which a live lease may execute actions. */
export const ACTIONABLE_STATES: readonly LeaseState[] = ["running", "booting"];

/** Backend kinds that drive the owner's local desktop (per-Space switch). */
export const LOCAL_DESKTOP_BACKEND_KINDS: readonly string[] = [
  "local",
  "desktop",
  "host",
  "native",
  "windows",
  "macos",
  "linux-desktop",
];

export interface LeaseSnapshot {
  computer_id: string;
  company_id: string;
  space_id: string;
  bot_id: string;
  backend_kind: string;
  state: string;
  lease_expires_at_ms: number;
  fence: number;
  updated_at_ms: number;
  last_activity_at_ms: number;
}

export type LeaseVerdict =
  | { allowed: true; [key: string]: unknown }
  | { allowed: false; reason: string; message: string };

function deny(reason: string, message: string): LeaseVerdict {
  return { allowed: false, reason, message };
}

function text(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}

/** A lease is live only unexpired AND in an actionable state. */
export function isLiveLease(lease: LeaseSnapshot, nowMs: number): boolean {
  return (
    lease.lease_expires_at_ms > nowMs &&
    (ACTIONABLE_STATES as readonly string[]).includes(lease.state)
  );
}

function ttlMs(value: unknown): number {
  // Default and floor are decisions, so they live here, not in Python.
  return typeof value === "number" && Number.isFinite(value)
    ? Math.max(1_000, value)
    : EXECUTION_LEASE_MS;
}

function desktopGate(
  backendKind: string,
  desktopEnabled: unknown,
): LeaseVerdict | null {
  if (!LOCAL_DESKTOP_BACKEND_KINDS.includes(backendKind)) return null;
  if (desktopEnabled === true) return null;
  return deny(
    "space_desktop_disabled",
    "local desktop control is off for this Space (default off; enable it per Space explicitly)",
  );
}

/** Shared holder check: exists, same Space, same Bot, current fence. */
function checked(
  lease: LeaseSnapshot | null,
  spaceId: string,
  botId: string,
  fence: unknown,
): LeaseVerdict | null {
  if (!text(botId)) return deny("bot_missing", "bot_missing");
  if (!lease) return deny("computer_not_found", "computer_not_found");
  if (lease.space_id !== spaceId) {
    return deny("cross_space", "computer belongs to another Space");
  }
  if (lease.bot_id !== botId) {
    return deny("not_lease_holder", "lease is held by another Bot");
  }
  if (typeof fence === "number" && fence !== lease.fence) {
    return deny(
      "stale_fence",
      `stale fence ${fence}; current fence is ${lease.fence} (lease was re-acquired)`,
    );
  }
  return null;
}

export function decideAcquire(input: {
  space_id: string;
  company_id: unknown;
  bot_id: unknown;
  backend_kind: unknown;
  computer_id: string;
  switch: boolean;
  now_ms: number;
  ttl_ms?: unknown;
  desktop_enabled: unknown;
  existing: LeaseSnapshot | null;
  space_leases: readonly LeaseSnapshot[];
}): LeaseVerdict {
  const company = text(input.company_id);
  if (!company) return deny("company_missing", "company_missing");
  const bot = text(input.bot_id);
  if (!bot) return deny("bot_missing", "bot_missing");
  const kind = text(input.backend_kind).toLowerCase();
  if (!kind) return deny("backend_kind_missing", "backend_kind_missing");
  const gate = desktopGate(kind, input.desktop_enabled);
  if (gate) return gate;
  const now = input.now_ms;
  const existing = input.existing;
  if (existing) {
    if (existing.space_id !== input.space_id || existing.company_id !== company) {
      return deny("cross_space", "computer belongs to another Space");
    }
    if (existing.state === "quarantined") {
      return deny("quarantined", "quarantined computer must be replaced");
    }
    if (existing.state === "replaced") {
      return deny("replaced", "computer was replaced");
    }
    if (existing.bot_id !== bot && !input.switch) {
      // Foreign live lease = busy (upstream hasForeignExecutionLease,
      // narrowed by the registry live definition).
      if (isLiveLease(existing, now)) {
        return deny(
          "computer_busy",
          "another Bot holds a live lease; explicit switch=True is required to take over",
        );
      }
      // A fresh booting/suspending claim is not stealable even if its
      // lease row already expired (upstream claim fencing).
      if (
        (existing.state === "booting" || existing.state === "suspending") &&
        !isAbandonedLifecycleClaim(new Date(existing.updated_at_ms), now)
      ) {
        return deny(
          "computer_busy",
          "another Bot holds a live lifecycle claim; explicit switch=True is required to take over",
        );
      }
    }
  }
  // One Bot, one live lease by default.
  const releaseIds: string[] = [];
  for (const other of input.space_leases) {
    if (other.computer_id === input.computer_id || other.bot_id !== bot) continue;
    if (!isLiveLease(other, now)) continue;
    if (!input.switch) {
      return deny(
        "bot_already_leased",
        "Bot already holds a live lease; explicit switch=True is required for a second computer",
      );
    }
    releaseIds.push(other.computer_id);
  }
  return {
    allowed: true,
    state: "running",
    backend_kind: kind,
    fence: nextFence(existing ? existing.fence : null),
    lease_expires_at_ms: now + ttlMs(input.ttl_ms),
    release_ids: releaseIds,
    release_state: "stopped",
    release_expires_at_ms: now,
  };
}

export function decideAction(input: {
  space_id: string;
  bot_id: string;
  fence?: unknown;
  now_ms: number;
  desktop_enabled: unknown;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, input.fence);
  if (bad) return bad;
  const lease = input.lease as LeaseSnapshot;
  if (lease.lease_expires_at_ms <= input.now_ms) {
    return deny("lease_expired", "expired lease: action refused");
  }
  if (!(ACTIONABLE_STATES as readonly string[]).includes(lease.state)) {
    return deny("computer_not_running", `computer state is ${lease.state}`);
  }
  const gate = desktopGate(lease.backend_kind, input.desktop_enabled);
  if (gate) return gate;
  return { allowed: true, fence: lease.fence };
}

export function decideRenew(input: {
  space_id: string;
  bot_id: string;
  fence?: unknown;
  now_ms: number;
  ttl_ms?: unknown;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, input.fence);
  if (bad) return bad;
  const lease = input.lease as LeaseSnapshot;
  // Expired leases cannot be renewed back to life; re-acquire bumps fence.
  if (lease.lease_expires_at_ms <= input.now_ms) {
    return deny("lease_expired", "expired lease cannot renew");
  }
  return {
    allowed: true,
    fence: lease.fence,
    lease_expires_at_ms: input.now_ms + ttlMs(input.ttl_ms),
  };
}

export function decideRelease(input: {
  space_id: string;
  bot_id: string;
  fence?: unknown;
  now_ms: number;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, input.fence);
  if (bad) return bad;
  const lease = input.lease as LeaseSnapshot;
  return {
    allowed: true,
    state: "stopped",
    fence: lease.fence,
    lease_expires_at_ms: Math.min(lease.lease_expires_at_ms, input.now_ms),
  };
}

export function decideTransition(input: {
  space_id: string;
  bot_id: string;
  to_state: string;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, undefined);
  if (bad) return bad;
  const lease = input.lease as LeaseSnapshot;
  const legal = LEASE_TRANSITIONS[lease.state as LeaseState] ?? [];
  if (!(legal as readonly string[]).includes(input.to_state)) {
    return deny(
      "illegal_transition",
      `${lease.state} -> ${input.to_state} is not allowed`,
    );
  }
  return { allowed: true, state: input.to_state };
}

export function decideWake(input: {
  space_id: string;
  bot_id: string;
  now_ms: number;
  ttl_ms?: unknown;
  desktop_enabled: unknown;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, undefined);
  if (bad) return bad;
  const lease = input.lease as LeaseSnapshot;
  if (lease.state === "quarantined" || lease.state === "replaced") {
    return deny("cannot_wake", `${lease.state} computer must be replaced`);
  }
  const gate = desktopGate(lease.backend_kind, input.desktop_enabled);
  if (gate) return gate;
  const path: string[] =
    lease.state === "running" ? [] : ["booting", "running"];
  let from = lease.state;
  for (const to of path) {
    const legal = LEASE_TRANSITIONS[from as LeaseState] ?? [];
    if (!(legal as readonly string[]).includes(to)) {
      return deny("illegal_transition", `${from} -> ${to} is not allowed`);
    }
    from = to;
  }
  return {
    allowed: true,
    state: "running",
    path,
    fence: nextFence(lease.fence),
    lease_expires_at_ms: input.now_ms + ttlMs(input.ttl_ms),
  };
}

export function decideReplace(input: {
  space_id: string;
  bot_id: string;
  now_ms: number;
  lease: LeaseSnapshot | null;
}): LeaseVerdict {
  const bad = checked(input.lease, input.space_id, input.bot_id, undefined);
  if (bad) return bad;
  return {
    allowed: true,
    state: "replaced",
    lease_expires_at_ms: input.now_ms,
  };
}

export function decideIdleSweep(input: {
  now_ms: number;
  idle_ms?: unknown;
  leases: readonly LeaseSnapshot[];
}): LeaseVerdict {
  const idle =
    typeof input.idle_ms === "number" && Number.isFinite(input.idle_ms)
      ? input.idle_ms
      : DEFAULT_SANDBOX_IDLE_MS;
  // Single idle authority: computer-idle.ts decideIdleSweep decides;
  // this lease op only shapes the registry verdict around it.
  const sweepIds = idleSweepIds(
    input.leases.map((lease) => ({
      computerId: lease.computer_id,
      state: lease.state,
      lastActivityAtMs: lease.last_activity_at_ms,
    })),
    idle,
    input.now_ms,
  );
  return {
    allowed: true,
    sweep_ids: sweepIds,
    state: "suspended",
    lease_expires_at_ms: input.now_ms,
  };
}

export function decideLiveForBot(input: {
  bot_id: string;
  now_ms: number;
  leases: readonly LeaseSnapshot[];
}): LeaseVerdict {
  const live = input.leases.find(
    (lease) => lease.bot_id === input.bot_id && isLiveLease(lease, input.now_ms),
  );
  return { allowed: true, computer_id: live ? live.computer_id : null };
}

export function decideDesktopGate(input: {
  desktop_enabled: unknown;
}): LeaseVerdict {
  if (input.desktop_enabled === true) return { allowed: true };
  return deny(
    "space_desktop_disabled",
    "local desktop control is off for this Space (default off; enable it per Space explicitly)",
  );
}

// ---------------------------------------------------------------------------
// Dispatch. Registry ops require space_id; idle sweep and the two pure
// helpers are system/pure ops with no Space of their own.
// ---------------------------------------------------------------------------

export const LEASE_METHODS: readonly string[] = [
  "lease_acquire",
  "lease_action",
  "lease_renew_decision",
  "lease_release_decision",
  "lease_transition",
  "lease_wake",
  "lease_replace",
  "lease_idle_sweep",
  "lease_live",
  "lease_desktop_gate",
  "lease_damage_recovery",
  "lease_abandoned_claim",
];

const SPACELESS = new Set(["lease_idle_sweep", "lease_damage_recovery", "lease_abandoned_claim"]);

function snapshot(value: unknown): LeaseSnapshot | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as LeaseSnapshot)
    : null;
}

function snapshots(value: unknown): LeaseSnapshot[] {
  return Array.isArray(value) ? (value as LeaseSnapshot[]) : [];
}

function num(value: unknown, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

export function dispatchComputerLease(request: {
  method: string;
  space_id?: string;
  params?: Record<string, unknown>;
}): unknown {
  const params = request.params ?? {};
  const spaceId = SPACELESS.has(request.method)
    ? ""
    : requireSpaceId(request.space_id);
  const now = num(params.now_ms, Date.now());
  switch (request.method) {
    case "lease_acquire":
      return decideAcquire({
        space_id: spaceId,
        company_id: params.company_id,
        bot_id: params.bot_id,
        backend_kind: params.backend_kind,
        computer_id: String(params.computer_id ?? ""),
        switch: params.switch === true,
        now_ms: now,
        ttl_ms: params.ttl_ms,
        desktop_enabled: params.desktop_enabled,
        existing: snapshot(params.existing),
        space_leases: snapshots(params.space_leases),
      });
    case "lease_action":
      return decideAction({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        fence: params.fence,
        now_ms: now,
        desktop_enabled: params.desktop_enabled,
        lease: snapshot(params.lease),
      });
    case "lease_renew_decision":
      return decideRenew({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        fence: params.fence,
        now_ms: now,
        ttl_ms: params.ttl_ms,
        lease: snapshot(params.lease),
      });
    case "lease_release_decision":
      return decideRelease({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        fence: params.fence,
        now_ms: now,
        lease: snapshot(params.lease),
      });
    case "lease_transition":
      return decideTransition({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        to_state: String(params.to_state ?? ""),
        lease: snapshot(params.lease),
      });
    case "lease_wake":
      return decideWake({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        now_ms: now,
        ttl_ms: params.ttl_ms,
        desktop_enabled: params.desktop_enabled,
        lease: snapshot(params.lease),
      });
    case "lease_replace":
      return decideReplace({
        space_id: spaceId,
        bot_id: String(params.bot_id ?? ""),
        now_ms: now,
        lease: snapshot(params.lease),
      });
    case "lease_idle_sweep":
      return decideIdleSweep({
        now_ms: now,
        idle_ms: params.idle_ms,
        leases: snapshots(params.leases),
      });
    case "lease_live":
      return decideLiveForBot({
        bot_id: String(params.bot_id ?? ""),
        now_ms: now,
        leases: snapshots(params.leases),
      });
    case "lease_desktop_gate":
      return decideDesktopGate({ desktop_enabled: params.desktop_enabled });
    case "lease_damage_recovery": {
      // Pure form of upstream damageRecovery booleans (see recovery core
      // for the timestamp form): only a later healthy save earns another
      // automatic recovery; fresh damaged machines are destroyed.
      const decision =
        params.already_auto_recovered === true &&
        params.healthy_save_after_recovery !== true
          ? "quarantine"
          : params.fresh === true
            ? "destroy"
            : "stop";
      return { allowed: true, decision };
    }
    case "lease_abandoned_claim": {
      const updated =
        typeof params.updated_at_ms === "number"
          ? new Date(params.updated_at_ms)
          : null;
      return { allowed: true, abandoned: isAbandonedLifecycleClaim(updated, now) };
    }
    default:
      throw new Error(`unknown computer lease method: ${String(request.method)}`);
  }
}
