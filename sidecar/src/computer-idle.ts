/**
 * JARVIS dual-engine sidecar core: computer idle-sleep / wake decisions.
 * Pure logic only — no database, no provider calls, no process state
 * except the one-shot stdin/stdout JSON entry at the bottom. Python owns
 * persistence and orchestration (checkpoint, stop, start) and passes
 * snapshots in; this module returns decisions and never becomes a
 * second source of truth.
 *
 * Attribution (Apache License 2.0):
 * Adapted from Rakazo, commit 1cf4ae3349e602973d8212eb30edb941a26698b3,
 * files:
 *   packages/adapters/src/computers/computer-idle.ts
 *     (idle thresholds + env parsers, schedule timing, active-limit and
 *      background-work caps, mayNeedSleep, sleep-hold ordering,
 *      sleepDeferReason, rateLimitEnds; the Prisma/provider/job
 *      orchestration in sleepComputerIfIdle / createIdleComputerSweeper
 *      is NOT ported — it stays Python-side, as with computer-lifecycle)
 *   packages/adapters/src/computers/computer-wake.ts
 *     (wakeable ref shaping: planned startSize + trial flag; the DB
 *      planComputerStart lookup stays Python-side)
 *   packages/core/src/computers/computer-state.ts
 *     (controlAfterPause, stoppedComputer, parkedControlWhere;
 *      RELEASED_CONTROL was already ported in computer-recovery.ts and
 *      is imported from there, not duplicated)
 * Rakazo's own NOTICE (OpenMausBot / hermes-official-plugins attributions
 * for its agent-import code) does not apply: none of that code is here.
 * License: https://www.apache.org/licenses/LICENSE-2.0
 *
 * JARVIS adaptations (not upstream):
 * - Every guarded entry requires a non-empty `space_id`; a computer
 *   belonging to another Space is rejected (CrossSpaceError), fail-closed.
 * - Env config is an injected map (default process.env) and clocks are
 *   epoch milliseconds, so decisions are pure over caller snapshots.
 * - Provider error classes cross the wire as a `kind` string;
 *   sleepDeferReason keeps the upstream instanceof ordering over kinds.
 * - Wake eligibility is decided against the legal state graph in
 *   computer-recovery.ts: quarantined / suspending / booting / unknown
 *   states are refused (IllegalTransitionError), never silently woken.
 * - dispatchComputerIdle is the IPC contract surface; dates cross the
 *   wire as epoch milliseconds.
 *
 * TypeScript here is erasable-syntax only (interfaces, unions, `as`), so
 * Node 24 runs this file directly with no build step.
 */
import { readFileSync } from "node:fs";
import process from "node:process";
import { pathToFileURL } from "node:url";

import {
  IllegalTransitionError,
  RELEASED_CONTROL,
  assertComputerTransition,
  assertSameSpace,
  isComputerState,
  requireSpaceId,
} from "./computer-recovery.ts";
import type { ComputerRef, ComputerState } from "./computer-recovery.ts";

// ---------------------------------------------------------------------------
// Upstream pure logic (computer-idle.ts), logic verbatim over snapshots.
// ---------------------------------------------------------------------------

export const DEFAULT_SANDBOX_IDLE_MS = 10 * 60 * 1000;
/**
 * Routine-triggered wakes have no human in chat about to send a follow-up, so suspend them
 * shortly after the routine finishes instead of waiting the full interactive idle timeout.
 */
const DEFAULT_ROUTINE_SANDBOX_IDLE_MS = 60 * 1000;
/**
 * Default uptime cap for providers that bill while running. Background work and viewers
 * do not extend it; executing runs, active user control leases, and a working coding agent
 * defer suspension.
 * COMPUTER_MAX_ACTIVE_MS configures the limit; 0 disables it.
 */
export const DEFAULT_COMPUTER_MAX_ACTIVE_MS = 2 * 60 * 60 * 1000;
/**
 * Background shell commands hold a billed computer awake without an active run or user viewer
 * for at most this long. COMPUTER_BACKGROUND_WORK_MAX_ACTIVE_MS configures it; 0 disables it.
 */
const DEFAULT_BACKGROUND_WORK_MAX_ACTIVE_MS = 30 * 60 * 1000;
/**
 * How long a run waiting for takeover keeps a computer that does not bill while running awake
 * after asking, so the user can answer the push and finish a login, Duo, or CAPTCHA step on the
 * same open page. Billed computers get no grace: an ignored request would keep them running.
 */
export const TAKEOVER_IDLE_GRACE_MS = 30 * 60 * 1000;
/**
 * A suspend claim this old belongs to a sleep job that died mid-checkpoint, usually with its
 * worker in a deploy. The computer is still up on its provider, so the next idle check takes the
 * claim over instead of leaving it running until its next use.
 */
export const ABANDONED_SUSPEND_CLAIM_MS = 60 * 60 * 1000;

export type IdleEnv = Record<string, string | undefined>;

export function sandboxIdleMs(env: IdleEnv = process.env): number {
  const raw = Number(env.SANDBOX_IDLE_MS ?? DEFAULT_SANDBOX_IDLE_MS);
  return Number.isFinite(raw) && raw >= 30_000 ? raw : DEFAULT_SANDBOX_IDLE_MS;
}

function routineSandboxIdleMs(env: IdleEnv): number {
  const idle = sandboxIdleMs(env);
  const raw = Number(env.ROUTINE_SANDBOX_IDLE_MS ?? DEFAULT_ROUTINE_SANDBOX_IDLE_MS);
  const routine = Number.isFinite(raw) && raw >= 30_000 ? raw : DEFAULT_ROUTINE_SANDBOX_IDLE_MS;
  return Math.min(routine, idle);
}

export function routineSleepNotAfterMs(nowMs: number, env: IdleEnv = process.env): number {
  return nowMs + routineSandboxIdleMs(env);
}

export function computerMaxActiveMs(env: IdleEnv = process.env): number {
  const raw = Number(env.COMPUTER_MAX_ACTIVE_MS?.trim() || DEFAULT_COMPUTER_MAX_ACTIVE_MS);
  return Number.isFinite(raw) && (raw === 0 || raw >= 60_000)
    ? raw
    : DEFAULT_COMPUTER_MAX_ACTIVE_MS;
}

function backgroundWorkMaxActiveMs(env: IdleEnv): number {
  const maxActive = computerMaxActiveMs(env);
  const configured = env.COMPUTER_BACKGROUND_WORK_MAX_ACTIVE_MS?.trim();
  if (maxActive === 0 && !configured) return 0;
  const raw = Number(configured || DEFAULT_BACKGROUND_WORK_MAX_ACTIVE_MS);
  const limit =
    Number.isFinite(raw) && (raw === 0 || raw >= 60_000)
      ? raw
      : DEFAULT_BACKGROUND_WORK_MAX_ACTIVE_MS;
  return limit > 0 && maxActive > 0 ? Math.min(limit, maxActive) : limit;
}

/**
 * Uptime cap for providers that do not bill while running, so one abandoned background command
 * cannot hold a self-hosted computer and its memory for days. COMPUTER_MAX_ACTIVE_UNBILLED_MS
 * configures it; unset, 0, or an invalid value leaves it off.
 */
export function unbilledComputerMaxActiveMs(env: IdleEnv = process.env): number {
  const raw = Number(env.COMPUTER_MAX_ACTIVE_UNBILLED_MS?.trim() || 0);
  return Number.isFinite(raw) && raw >= 60_000 ? raw : 0;
}

export function computerIdleSleepEnabled(env: IdleEnv = process.env): boolean {
  return env.SANDBOX_IDLE_MS?.trim() !== "0";
}

/** Pure timing half of upstream scheduleComputerSleep (job enqueue stays Python-side). */
export function sleepCheckAtMs(
  nowMs: number,
  env: IdleEnv = process.env,
  notAfterMs?: number | null,
  notBeforeMs?: number | null,
): number {
  const idleAt = nowMs + sandboxIdleMs(env);
  return Math.max(
    notAfterMs != null ? Math.min(idleAt, notAfterMs) : idleAt,
    notBeforeMs ?? 0,
  );
}

/** When a rate-limited provider said it takes requests again. */
export function rateLimitEndsMs(
  retryAfterMs: number | null | undefined,
  nowMs: number,
): number | null {
  return retryAfterMs ? nowMs + retryAfterMs : null;
}

export interface IdleComputerSnapshot {
  state: string;
  providerRef: string | null;
  kind: string;
  space_id?: string;
  updatedAtMs: number;
  runningSinceMs?: number | null;
  /** sandboxKindCapabilities(kind).runsOnUserMachine, resolved by the caller. */
  runsOnUserMachine: boolean;
  /** sandbox.billsWhileRunning(ref) === true, resolved by the caller. */
  billsWhileRunning: boolean;
  activeControl: boolean;
  allowanceUsed: boolean;
  /** Status of the run holding the computer, if any ("waiting_takeover" or executing). */
  holdingRunStatus?: string | null;
  /** Takeover grace deadline for unbilled computers, if a takeover is waiting. */
  takeoverGraceEndsAtMs?: number | null;
  backgroundWork?: "idle" | "active" | "unknown";
  codingAgentActive?: boolean;
  /**
   * JARVIS sweep adaptation: upstream reaches sleepComputerIfIdle via a
   * timer set for sandboxIdleMs after last activity; a sweep caller
   * passes lastActivityAtMs and the same due-ness is decided here.
   */
  lastActivityAtMs?: number | null;
}

function activeLimitReached(
  computer: IdleComputerSnapshot,
  nowMs: number,
  env: IdleEnv,
): boolean {
  // Electron owns a native computer's lifetime.
  if (computer.runsOnUserMachine) return false;
  const limit = computer.billsWhileRunning
    ? computerMaxActiveMs(env)
    : unbilledComputerMaxActiveMs(env);
  return limit > 0 && computer.runningSinceMs != null && nowMs - computer.runningSinceMs >= limit;
}

function backgroundWorkCapEndsAtMs(
  computer: IdleComputerSnapshot,
  env: IdleEnv,
): number | null {
  if (computer.runsOnUserMachine) return null;
  if (!computer.billsWhileRunning) return null;
  const limit = backgroundWorkMaxActiveMs(env);
  if (limit <= 0 || computer.runningSinceMs == null) return null;
  return computer.runningSinceMs + limit;
}

/** A running computer, or one whose suspend claim was abandoned while it was still up. */
export function mayNeedSleep(
  computer: { state: string; updatedAtMs: number },
  nowMs: number,
): boolean {
  return (
    computer.state === "running" ||
    (computer.state === "suspending" &&
      nowMs - computer.updatedAtMs >= ABANDONED_SUSPEND_CLAIM_MS)
  );
}

export type SleepHold =
  | "computer_run"
  | "takeover"
  | "background_work"
  | "background_work_unknown"
  | "coding_agent";

export interface IdleSleepDecision {
  action: "sleep" | "hold" | "skip";
  reason: SleepHold | "idle_not_due" | "disabled" | "no_provider_ref" | "not_may_need_sleep" | "runs_on_user_machine" | null;
  limitReached: boolean;
  nextCheckAtMs: number | null;
}

/**
 * Decision half of upstream sleepComputerIfIdle, in upstream order:
 * past the lifetime limit only a run executing right now, or a coding
 * agent CLI still writing its session, holds the computer up; otherwise
 * a run waiting for takeover holds an unbilled computer for
 * TAKEOVER_IDLE_GRACE_MS; once the allowance is spent, nothing holds it
 * up. Checkpoint/stop execution stays Python-side.
 */
export function idleSleepDecision(
  computer: IdleComputerSnapshot,
  nowMs: number,
  env: IdleEnv = process.env,
): IdleSleepDecision {
  if (!computerIdleSleepEnabled(env)) {
    return { action: "skip", reason: "disabled", limitReached: false, nextCheckAtMs: null };
  }
  if (!computer.providerRef) {
    return { action: "skip", reason: "no_provider_ref", limitReached: false, nextCheckAtMs: null };
  }
  if (!mayNeedSleep(computer, nowMs)) {
    return { action: "skip", reason: "not_may_need_sleep", limitReached: false, nextCheckAtMs: null };
  }
  // Native computers have no provisioned runtime to suspend; Electron owns their lifetime.
  if (computer.runsOnUserMachine) {
    return { action: "skip", reason: "runs_on_user_machine", limitReached: false, nextCheckAtMs: null };
  }

  const limitReached =
    computer.allowanceUsed || activeLimitReached(computer, nowMs, env);
  if (
    !limitReached &&
    computer.lastActivityAtMs != null &&
    nowMs - computer.lastActivityAtMs < sandboxIdleMs(env)
  ) {
    return {
      action: "hold",
      reason: "idle_not_due",
      limitReached,
      nextCheckAtMs: computer.lastActivityAtMs + sandboxIdleMs(env),
    };
  }
  const holdingRun: SleepHold | null = computer.allowanceUsed
    ? null
    : computer.holdingRunStatus
      ? computer.holdingRunStatus === "waiting_takeover"
        ? "takeover"
        : "computer_run"
      : null;
  const backgroundWorkCap = computer.activeControl
    ? null
    : backgroundWorkCapEndsAtMs(computer, env);
  const backgroundWorkLimited =
    limitReached || (backgroundWorkCap != null && nowMs >= backgroundWorkCap);
  const backgroundHold = (): SleepHold | null => {
    if (computer.allowanceUsed) return null;
    if (!backgroundWorkLimited) {
      const work = computer.backgroundWork ?? "idle";
      if (work !== "idle") return work === "active" ? "background_work" : "background_work_unknown";
    }
    if (computer.codingAgentActive) return "coding_agent";
    return null;
  };
  const takeoverHeldUntil =
    holdingRun || computer.allowanceUsed || computer.activeControl || computer.billsWhileRunning
      ? null
      : (computer.takeoverGraceEndsAtMs ?? null);

  const hold = holdingRun ?? (takeoverHeldUntil ? "takeover" : backgroundHold());
  if (hold) {
    // Recheck when the takeover grace or background-work cap ends so the computer sleeps on time.
    const nextCheckBefore =
      takeoverHeldUntil ??
      (hold === "background_work" || hold === "background_work_unknown"
        ? backgroundWorkCap
        : null);
    return {
      action: "hold",
      reason: hold,
      limitReached,
      nextCheckAtMs: sleepCheckAtMs(nowMs, env, nextCheckBefore),
    };
  }
  return { action: "sleep", reason: null, limitReached, nextCheckAtMs: null };
}

/** Why a save or stop that failed with this error kind left the computer up, to be tried again later. */
export function sleepDeferReason(errorKind: string, detail?: string | null): string | null {
  return errorKind === "rate_limited"
    ? "rate_limited"
    : errorKind === "unresponsive"
      ? "unresponsive"
      : errorKind === "unavailable"
        ? "unavailable"
        : errorKind === "workspace_too_large"
          ? detail === "bytes"
            ? "too_large"
            : "too_many_files"
          : errorKind === "workspace_save_failed"
            ? (detail ?? null)
            : errorKind === "home_save_conflict"
              ? "saved_elsewhere"
              : errorKind === "browser_still_running"
                ? "browser_running"
                : null;
}

// ---------------------------------------------------------------------------
// Upstream pure logic (computer-state.ts), logic verbatim.
// ---------------------------------------------------------------------------

/** End access now, keeping the lease and bot until resume can stop their guest processes. */
export function controlAfterPause(leaseId: string | null) {
  return leaseId
    ? { controlHolder: "none" as const, controlLeaseExpiresAtMs: 0 }
    : {
        controlHolder: RELEASED_CONTROL.controlHolder,
        controlLeaseId: null,
        controlUserId: null,
        controlLeaseExpiresAtMs: null,
        controlBotId: null,
      };
}

/**
 * The fields a stop writes. A `kept` machine still holds its disk with the provider, so the next
 * start resumes it; a `gone` one was destroyed or lost and the next start restores the saved home.
 * `keep` control leaves a person's lease for `expireComputerControl` to end, which also stops the
 * provider taking their input and continues a run waiting on them.
 */
export function stoppedComputer(options: {
  machine: "kept" | "gone";
  control: "release" | "keep";
}) {
  return {
    state: "stopped" satisfies ComputerState,
    runningSinceMs: null,
    ...(options.machine === "gone" ? { providerRef: null } : {}),
    ...(options.control === "release" ? RELEASED_CONTROL : {}),
  };
}

/**
 * A person's control parked while an update reserves the computer: the holder reads "none" so
 * no bot or person can take it, while the lease and bot stay so the update can hand it back or
 * end it. Matches rows parked for `botId` and, when given, that lease.
 */
export function parkedControlWhere(parked: {
  botId?: string;
  leaseId?: string | null | { not: null };
}) {
  return {
    controlHolder: "none",
    ...(parked.botId !== undefined ? { controlBotId: parked.botId } : {}),
    ...(parked.leaseId !== undefined ? { controlLeaseId: parked.leaseId } : {}),
  } as const;
}

/** Parks a person's control for an update; see `parkedControlWhere`. */
export const PARKED_CONTROL = { controlHolder: "none" } as const;

// ---------------------------------------------------------------------------
// Wake decision (computer-wake.ts ref shaping + legal-graph eligibility).
// ---------------------------------------------------------------------------

export interface WakeDecision {
  action: "already_running" | "boot";
  from: ComputerState;
  /** Planned start size from the caller's planComputerStart snapshot. */
  startSize: string | null;
  trial: boolean;
}

export function wakeDecision(input: {
  space_id: string;
  computer_space_id?: string;
  state: string;
  startSize?: string | null;
  trial?: boolean;
}): WakeDecision {
  const spaceId = requireSpaceId(input.space_id);
  assertSameSpace(spaceId, input.computer_space_id, "computer");
  if (!isComputerState(input.state)) {
    throw new IllegalTransitionError(`unknown computer state in wake ${String(input.state)}`);
  }
  if (input.state === "running") {
    return {
      action: "already_running",
      from: input.state,
      startSize: input.startSize ?? null,
      trial: input.trial === true,
    };
  }
  // Quarantined machines must be replaced, never woken; suspending/booting
  // claims must resolve first. Only stopped/suspended/error may boot.
  if (input.state !== "stopped" && input.state !== "suspended" && input.state !== "error") {
    throw new IllegalTransitionError(
      `illegal computer transition ${input.state} -> booting (wake refused)`,
    );
  }
  assertComputerTransition({
    space_id: spaceId,
    computer_space_id: input.computer_space_id,
    from: input.state,
    to: "booting",
  });
  return {
    action: "boot",
    from: input.state,
    startSize: input.startSize ?? null,
    trial: input.trial === true,
  };
}


// Provider error classes (upstream sandbox-errors / home-object-store /
// computer-screens stand-ins, converged from the backend-five3 sidecar
// 2026-12-19). sleepDeferReason above classifies by kind string across
// the wire; these classes are the in-process shapes it mirrors.
export class SandboxRateLimitError extends Error {
  readonly retryAfterMs?: number;
  constructor(message = "rate limited", retryAfterMs?: number) {
    super(message); this.name = "SandboxRateLimitError"; this.retryAfterMs = retryAfterMs;
  }
}
export class SandboxUnresponsiveError extends Error {
  constructor(message = "unresponsive") { super(message); this.name = "SandboxUnresponsiveError"; }
}
export class SandboxUnavailableError extends Error {
  constructor(message = "unavailable") { super(message); this.name = "SandboxUnavailableError"; }
}
export class WorkspaceTooLargeError extends Error {
  readonly limit: "bytes" | "files";
  constructor(limit: "bytes" | "files" = "bytes") {
    super("workspace too large"); this.name = "WorkspaceTooLargeError"; this.limit = limit;
  }
}
export class WorkspaceSaveFailedError extends Error {
  readonly reason: string;
  constructor(reason = "save_failed") {
    super(reason); this.name = "WorkspaceSaveFailedError"; this.reason = reason;
  }
}
export class HomeSaveConflictError extends Error {
  constructor(message = "saved elsewhere") { super(message); this.name = "HomeSaveConflictError"; }
}
export class BrowserStillRunningError extends Error {
  constructor(message = "browser running") { super(message); this.name = "BrowserStillRunningError"; }
}

export interface IdleSandboxShape {
  billsWhileRunning?: (ref: ComputerRef) => boolean;
  keepsHome?: (computer: ComputerRef) => Promise<boolean>;
  describe: () => { capabilities: { persistentHome: boolean } };
}

/** Whether the provider running `computer` keeps its disk when it stops. */
export function providerKeepsHome(
  sandbox: IdleSandboxShape,
  computer: ComputerRef,
): Promise<boolean> {
  return (
    sandbox.keepsHome?.(computer) ?? Promise.resolve(sandbox.describe().capabilities.persistentHome)
  );
}

export interface WakeDeps {
  planComputerStart: (computerId: string) => Promise<{ size: string; trial?: boolean }>;
  toComputerRef: (computer: {
    id: string; homeKey: string; kind: string; providerRef: string | null;
  }) => ComputerRef;
}

/** A reference to a running computer that, if a call through it has to
 * wake the machine, starts it at its planned size (computer-wake.ts). */
export async function wakeableComputerRef(
  deps: WakeDeps,
  computer: { id: string; homeKey: string; kind: string; providerRef: string | null },
): Promise<ComputerRef> {
  const { size, trial } = await deps.planComputerStart(computer.id);
  return { ...deps.toComputerRef(computer), startSize: size, ...(trial ? { trial: true } : {}) };
}

/** Idle reclaim sweep set (backend-five3 decideIdleSweep, converged
 * here so idle判定 has one home): running computers idle past the
 * threshold suspend. Pure; Python persists. */
export function decideIdleSweep(
  computers: Array<{ computerId: string; state: string; lastActivityAtMs: number }>,
  idleMs: number,
  nowMs: number,
): string[] {
  return computers
    .filter((c) => c.state === "running" && nowMs - c.lastActivityAtMs >= idleMs)
    .map((c) => c.computerId);
}

// ---------------------------------------------------------------------------
// IPC dispatch contract. Request: { method, space_id, params }.
// Dates are epoch ms on the wire; undefined becomes null in results.
// ---------------------------------------------------------------------------

export interface ComputerIdleRequest {
  method: string;
  space_id: string;
  params?: Record<string, unknown>;
}

function asRecord(value: unknown, what: string): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error(`${what} must be an object`);
  }
  return value as Record<string, unknown>;
}

function envOf(params: Record<string, unknown>): IdleEnv {
  if (params.env === undefined || params.env === null) return process.env;
  const raw = asRecord(params.env, "params.env");
  const env: IdleEnv = {};
  for (const [key, value] of Object.entries(raw)) {
    if (typeof value === "string") env[key] = value;
  }
  return env;
}

function nowOf(params: Record<string, unknown>): number {
  return typeof params.nowMs === "number" ? params.nowMs : Date.now();
}

export function dispatchComputerIdle(request: ComputerIdleRequest): unknown {
  const spaceId = requireSpaceId(request?.space_id);
  const params = asRecord(request.params ?? {}, "params");
  const env = envOf(params);
  const nowMs = nowOf(params);
  switch (request.method) {
    case "idle_config": {
      return {
        enabled: computerIdleSleepEnabled(env),
        sandboxIdleMs: sandboxIdleMs(env),
        routineSleepNotAfterMs: routineSleepNotAfterMs(nowMs, env),
        computerMaxActiveMs: computerMaxActiveMs(env),
        unbilledComputerMaxActiveMs: unbilledComputerMaxActiveMs(env),
        takeoverIdleGraceMs: TAKEOVER_IDLE_GRACE_MS,
        abandonedSuspendClaimMs: ABANDONED_SUSPEND_CLAIM_MS,
      };
    }
    case "sleep_decision": {
      const computer = asRecord(params.computer, "params.computer") as unknown as IdleComputerSnapshot;
      assertSameSpace(spaceId, computer.space_id, "computer");
      return idleSleepDecision(computer, nowMs, env);
    }
    case "schedule_sleep": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      if (!computerIdleSleepEnabled(env)) return { scheduled: false, atMs: null };
      return {
        scheduled: true,
        atMs: sleepCheckAtMs(
          nowMs,
          env,
          typeof params.notAfterMs === "number" ? params.notAfterMs : null,
          typeof params.notBeforeMs === "number" ? params.notBeforeMs : null,
        ),
      };
    }
    case "wake_decision": {
      return wakeDecision({
        space_id: spaceId,
        computer_space_id: params.computer_space_id as string | undefined,
        state: String(params.state),
        startSize: typeof params.startSize === "string" ? params.startSize : null,
        trial: params.trial === true,
      });
    }
    case "stopped_fields": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      const machine = params.machine === "gone" ? "gone" : "kept";
      const control = params.control === "keep" ? "keep" : "release";
      return stoppedComputer({ machine, control });
    }
    case "control_after_pause": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      return controlAfterPause(
        typeof params.leaseId === "string" ? params.leaseId : null,
      );
    }
    case "parked_control_where": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      return parkedControlWhere({
        botId: typeof params.botId === "string" ? params.botId : undefined,
        leaseId:
          typeof params.leaseId === "string" || params.leaseId === null
            ? (params.leaseId as string | null)
            : undefined,
      });
    }
    case "sleep_defer_reason": {
      return {
        reason: sleepDeferReason(
          String(params.errorKind ?? ""),
          typeof params.detail === "string" ? params.detail : null,
        ),
        rateLimitEndsMs: rateLimitEndsMs(
          typeof params.retryAfterMs === "number" ? params.retryAfterMs : null,
          nowMs,
        ),
      };
    }
    case "idle_sweep": {
      const computers = Array.isArray(params.computers) ? params.computers : [];
      return {
        computerIds: decideIdleSweep(
          computers as Array<{ computerId: string; state: string; lastActivityAtMs: number }>,
          typeof params.idleMs === "number" ? params.idleMs : sandboxIdleMs(env),
          nowMs,
        ),
      };
    }
    default:
      throw new Error(`unknown computer idle method: ${String(request.method)}`);
  }
}

// One-shot JSON entry: `echo '<request>' | node sidecar/src/computer-idle.ts`
// prints { ok: true, result } or { ok: false, error: { name, message } }.
// The persistent sidecar host imports dispatchComputerIdle instead and
// owns process lifecycle/IPC; this entry exists so the contract is runnable
// and testable before/without that host. It holds no state between calls.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as ComputerIdleRequest;
    process.stdout.write(JSON.stringify({ ok: true, result: dispatchComputerIdle(request) }));
  } catch (error) {
    const err = error as Error;
    process.stdout.write(
      JSON.stringify({ ok: false, error: { name: err.name, message: err.message } }),
    );
    process.exitCode = 1;
  }
}
