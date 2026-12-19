// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Computer lifecycle transition engine -- the single transition authority
// for JARVIS Computer leases (dual-engine ruling, Hughes 2026-12-19).
//
// Provenance: state set and lifecycle semantics from Rakazo
// (elie222/rakazo @ 1cf4ae3, Apache-2.0)
// packages/adapters/src/computers/computer-lifecycle.ts +
// computer-recovery.ts + computer-execution-lease.ts. Upstream performs
// transitions as Prisma compare-and-swap writes inside provisionComputer /
// replaceComputer orchestration (provider calls, Postgres); that
// orchestration is not portable without the Rakazo monorepo, so the
// transition *decision* core lives here as a pure engine and the Python
// ComputerLeaseRegistry (SQLite, the single persistent truth) persists
// exactly what this engine approves. The transition table itself was
// authored in the Jarvis lease shard from the Rakazo state set and is
// moved here verbatim -- Python no longer carries a copy. Quarantined
// machines must be replaced, never woken; "replaced" is terminal.
import type { ComputerState } from "./types.ts";

export const COMPUTER_STATES: readonly ComputerState[] = [
  "stopped", "booting", "running", "suspending", "suspended",
  "error", "quarantined", "replaced",
];

/** Legal lifecycle transitions. Anything not listed is denied
 * (fail-closed); quarantined machines must be replaced, never woken. */
export const TRANSITIONS: Readonly<Record<ComputerState, readonly ComputerState[]>> = {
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
export const ACTIONABLE_STATES: ReadonlySet<ComputerState> = new Set(["running", "booting"]);

export function isComputerState(value: unknown): value is ComputerState {
  return typeof value === "string" && (COMPUTER_STATES as readonly string[]).includes(value);
}

export interface TransitionVerdict {
  allowed: boolean;
  from: ComputerState;
  to: ComputerState;
  reason?: "illegal_transition";
}

export function decideTransition(from: unknown, to: unknown): TransitionVerdict {
  if (!isComputerState(from) || !isComputerState(to)) {
    return {
      allowed: false,
      from: (isComputerState(from) ? from : "error") as ComputerState,
      to: (isComputerState(to) ? to : "error") as ComputerState,
      reason: "illegal_transition",
    };
  }
  const allowed = TRANSITIONS[from].includes(to);
  return { allowed, from, to, ...(allowed ? {} : { reason: "illegal_transition" as const }) };
}

/** Wake path: suspended/stopped/error -> booting -> running.
 * Quarantined/replaced machines cannot wake; running is a no-op path. */
export function decideWake(from: unknown): { allowed: boolean; path: ComputerState[]; reason?: string } {
  if (!isComputerState(from)) return { allowed: false, path: [], reason: "illegal_transition" };
  if (from === "quarantined" || from === "replaced") {
    return { allowed: false, path: [], reason: "cannot_wake" };
  }
  if (from === "running") return { allowed: true, path: [] };
  const path: ComputerState[] = ["booting", "running"];
  let current: ComputerState = from;
  for (const step of path) {
    if (!decideTransition(current, step).allowed) {
      return { allowed: false, path: [], reason: "illegal_transition" };
    }
    current = step;
  }
  return { allowed: true, path };
}

/** Idle reclaim decision (Rakazo computer-idle.ts semantics): a running
 * computer idle past the threshold suspends. Pure; Python persists. */
export function decideIdleSweep(
  computers: Array<{ computerId: string; state: string; lastActivityAtMs: number }>,
  idleMs: number,
  nowMs: number,
): string[] {
  return computers
    .filter((c) => c.state === "running" && nowMs - c.lastActivityAtMs >= idleMs)
    .map((c) => c.computerId);
}

// Verbatim from Rakazo computer-lifecycle.ts (error shape; upstream code
// COMPUTER_RECOVERY_REQUIRED_ERROR from @rakazo/contracts).
export const COMPUTER_RECOVERY_REQUIRED_ERROR = "computer_recovery_required";
/**
 * A stop was not confirmed, or the system stayed damaged after its automatic recovery, so this
 * computer remains isolated until recovery.
 */
export class ComputerRecoveryRequiredError extends Error {
  constructor() {
    super(COMPUTER_RECOVERY_REQUIRED_ERROR);
    this.name = "ComputerRecoveryRequiredError";
  }
}
