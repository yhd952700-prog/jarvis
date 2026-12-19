// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Ported pure decision core from Rakazo
// packages/adapters/src/computers/computer-idle.ts
// (elie222/rakazo @ 1cf4ae3, Apache-2.0): idle/max-active timing
// constants and env readers, sleep-defer classification, provider-home
// and active-limit decisions, verbatim. The sweeper/sleep orchestration
// (Prisma queries, job queue, sandbox checkpoint/stop calls) is not
// portable without the Rakazo monorepo; in JARVIS the Python registry
// persists the sweep this engine decides (decideIdleSweep in
// computer-lifecycle.ts). Sandbox error classes are local stand-ins
// with the fields the classification reads (upstream:
// sandbox/sandbox-errors.ts, storage/home-object-store.ts,
// screens/computer-screens.ts).
import type { ComputerRef } from "./types.ts";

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

export function sandboxIdleMs(): number {
  const raw = Number(process.env.SANDBOX_IDLE_MS ?? DEFAULT_SANDBOX_IDLE_MS);
  return Number.isFinite(raw) && raw >= 30_000 ? raw : DEFAULT_SANDBOX_IDLE_MS;
}

function routineSandboxIdleMs(): number {
  const idle = sandboxIdleMs();
  const raw = Number(process.env.ROUTINE_SANDBOX_IDLE_MS ?? DEFAULT_ROUTINE_SANDBOX_IDLE_MS);
  const routine = Number.isFinite(raw) && raw >= 30_000 ? raw : DEFAULT_ROUTINE_SANDBOX_IDLE_MS;
  return Math.min(routine, idle);
}

export function routineSleepNotAfter(now = Date.now()): Date {
  return new Date(now + routineSandboxIdleMs());
}

export function computerMaxActiveMs(): number {
  const raw = Number(process.env.COMPUTER_MAX_ACTIVE_MS?.trim() || DEFAULT_COMPUTER_MAX_ACTIVE_MS);
  return Number.isFinite(raw) && (raw === 0 || raw >= 60_000)
    ? raw
    : DEFAULT_COMPUTER_MAX_ACTIVE_MS;
}

function backgroundWorkMaxActiveMs(): number {
  const maxActive = computerMaxActiveMs();
  const configured = process.env.COMPUTER_BACKGROUND_WORK_MAX_ACTIVE_MS?.trim();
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
export function unbilledComputerMaxActiveMs(): number {
  const raw = Number(process.env.COMPUTER_MAX_ACTIVE_UNBILLED_MS?.trim() || 0);
  return Number.isFinite(raw) && raw >= 60_000 ? raw : 0;
}

export function computerIdleSleepEnabled(): boolean {
  return process.env.SANDBOX_IDLE_MS?.trim() !== "0";
}

/** When a rate-limited provider said it takes requests again. */
export function rateLimitEnds(error: unknown): Date | undefined {
  return error instanceof SandboxRateLimitError && error.retryAfterMs
    ? new Date(Date.now() + error.retryAfterMs)
    : undefined;
}

export interface IdleSandboxShape {
  billsWhileRunning?: (ref: ComputerRef) => boolean;
  keepsHome?: (computer: ComputerRef) => Promise<boolean>;
  describe: () => { capabilities: { persistentHome: boolean } };
}

export function activeLimitReached(
  sandbox: IdleSandboxShape,
  ref: ComputerRef,
  runningSince: Date | null | undefined,
  runsOnUserMachine: boolean,
): boolean {
  // Electron owns a native computer's lifetime.
  if (runsOnUserMachine) return false;
  const limit =
    sandbox.billsWhileRunning?.(ref) === true
      ? computerMaxActiveMs()
      : unbilledComputerMaxActiveMs();
  return limit > 0 && runningSince != null && Date.now() - runningSince.getTime() >= limit;
}

export function backgroundWorkCapEndsAt(
  sandbox: IdleSandboxShape,
  ref: ComputerRef,
  runningSince: Date | null | undefined,
  runsOnUserMachine: boolean,
): Date | undefined {
  if (runsOnUserMachine) return undefined;
  if (sandbox.billsWhileRunning?.(ref) !== true) return undefined;
  const limit = backgroundWorkMaxActiveMs();
  if (limit <= 0 || runningSince == null) return undefined;
  return new Date(runningSince.getTime() + limit);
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

/** A running computer, or one whose suspend claim was abandoned while it was still up. */
export function mayNeedSleep(computer: { state: string; updatedAt: Date }): boolean {
  return (
    computer.state === "running" ||
    (computer.state === "suspending" &&
      Date.now() - computer.updatedAt.getTime() >= ABANDONED_SUSPEND_CLAIM_MS)
  );
}

/** Why a save or stop that failed with `error` left the computer up, to be tried again later. */
export function sleepDeferReason(error: unknown): string | undefined {
  return error instanceof SandboxRateLimitError
    ? "rate_limited"
    : error instanceof SandboxUnresponsiveError
      ? "unresponsive"
      : error instanceof SandboxUnavailableError
        ? "unavailable"
        : error instanceof WorkspaceTooLargeError
          ? error.limit === "bytes"
            ? "too_large"
            : "too_many_files"
          : error instanceof WorkspaceSaveFailedError
            ? error.reason
            : error instanceof HomeSaveConflictError
              ? "saved_elsewhere"
              : error instanceof BrowserStillRunningError
                ? "browser_running"
                : undefined;
}
