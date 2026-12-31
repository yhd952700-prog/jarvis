// Computer lifecycle dispatch: the backend-five3 sidecar's method
// surface (computer.transition / wake / idleSweep / recovery helpers),
// converged into the single top-level sidecar 2026-12-19.
//
// Single-authority note: this file holds NO second transition table.
// The registry lifecycle graph lives only in computer-lease.ts
// (LEASE_TRANSITIONS, identical to the backend-five3 TRANSITIONS);
// wake eligibility lives only in computer-idle.ts (wakeDecision);
// idle sweep only in computer-idle.ts (decideIdleSweep); recovery
// decisions only in computer-recovery.ts. This module only routes
// and shapes JSON, plus the Space/approval dual guard
// (approval/approval.ts) the backend-five3 server applied.
import { validateSpaceContext } from "./approval/approval.ts";
import type { SpaceContext } from "./approval/approval.ts";
import {
  EXECUTION_LEASE_MS,
  LEASE_TRANSITIONS,
  hasForeignExecutionLease,
  isAbandonedLifecycleClaim,
  isLiveSuspending,
} from "./computer-lease.ts";
import type { LeaseState } from "./computer-lease.ts";
import {
  computerIdleSleepEnabled,
  computerMaxActiveMs,
  decideIdleSweep,
  mayNeedSleep,
  routineSleepNotAfterMs,
  sandboxIdleMs,
  unbilledComputerMaxActiveMs,
  wakeDecision,
} from "./computer-idle.ts";
import {
  COMPUTER_STATES,
  damageRecovery,
  failedProvision,
  failedReplacementState,
  needsWorkspaceRestore,
  provisionRollback,
} from "./computer-recovery.ts";
import type { ComputerState } from "./computer-recovery.ts";
import { screenLeaseIdForRun } from "./screen-lease.ts";

export { COMPUTER_STATES };
/** Registry transition graph (single copy in computer-lease.ts). */
export const TRANSITIONS = LEASE_TRANSITIONS;

export interface TransitionVerdict {
  allowed: boolean;
  from: ComputerState;
  to: ComputerState;
  reason?: "illegal_transition";
}

function isState(value: unknown): value is LeaseState {
  return typeof value === "string" && (COMPUTER_STATES as readonly string[]).includes(value);
}

/** Pure transition verdict over the single registry graph. */
export function decideTransition(from: unknown, to: unknown): TransitionVerdict {
  if (!isState(from) || !isState(to)) {
    return {
      allowed: false,
      from: (isState(from) ? from : "error") as ComputerState,
      to: (isState(to) ? to : "error") as ComputerState,
      reason: "illegal_transition",
    };
  }
  const allowed = LEASE_TRANSITIONS[from].includes(to);
  return {
    allowed,
    from: from as ComputerState,
    to: to as ComputerState,
    ...(allowed ? {} : { reason: "illegal_transition" as const }),
  };
}

/** Wake path verdict, delegating eligibility to computer-idle.ts. */
export function decideWake(
  from: unknown,
  spaceId = "system",
): { allowed: boolean; path: ComputerState[]; reason?: string } {
  if (!isState(from)) return { allowed: false, path: [], reason: "illegal_transition" };
  if (from === "quarantined" || from === "replaced") {
    return { allowed: false, path: [], reason: "cannot_wake" };
  }
  try {
    const decision = wakeDecision({ space_id: spaceId, state: from });
    return decision.action === "already_running"
      ? { allowed: true, path: [] }
      : { allowed: true, path: ["booting", "running"] };
  } catch {
    return { allowed: false, path: [], reason: "illegal_transition" };
  }
}

type Params = Record<string, unknown>;

function dateOrNull(value: unknown): Date | null {
  return typeof value === "number" && Number.isFinite(value) ? new Date(value) : null;
}

function guard(params: Params): void {
  const verdict = validateSpaceContext(params as SpaceContext);
  if (!verdict.allowed) {
    throw Object.assign(new Error(verdict.reason), { reason: verdict.reason });
  }
}

export const LIFECYCLE_OPS: readonly string[] = [
  "transition", "wake", "idleSweep", "damageRecovery",
  "provisionRollback", "failedProvision", "needsWorkspaceRestore",
  "failedReplacementState", "isAbandonedClaim", "isLiveSuspending",
  "hasForeignLease", "screenLeaseId", "idlePolicy", "mayNeedSleep",
];

/** Dispatch one lifecycle op (payload = backend-five3 params shape). */
export function dispatchComputerLifecycle(op: string, p: Params): unknown {
  switch (op) {
    case "transition":
      guard(p);
      return decideTransition(p.from, p.to);
    case "wake":
      guard(p);
      return decideWake(p.from, typeof p.spaceId === "string" ? p.spaceId : "system");
    case "idleSweep":
      return {
        computerIds: decideIdleSweep(
          (p.computers as Array<{ computerId: string; state: string; lastActivityAtMs: number }>) ?? [],
          Number(p.idleMs ?? sandboxIdleMs()),
          Number(p.nowMs ?? Date.now()),
        ),
      };
    case "damageRecovery":
      return {
        action: damageRecovery(
          {
            homeRevisionAt: dateOrNull(p.homeRevisionAtMs),
            autoRecoveredAt: dateOrNull(p.autoRecoveredAtMs),
          },
          {
            id: String(p.computerId ?? ""),
            kind: String(p.kind ?? ""),
            providerRef: (p.providerRef as string | null) ?? null,
            fresh: p.fresh === true,
          },
        ),
      };
    case "provisionRollback":
      return {
        ref: provisionRollback(
          (p.ref as never) ?? undefined, p.reconnecting === true, p.damaged === true) ?? null,
      };
    case "failedProvision":
      return failedProvision(p.existing as never, p.input as never);
    case "needsWorkspaceRestore":
      return {
        restore: needsWorkspaceRestore(p.existing as never, p.ref as never, p.reclaimed === true),
      };
    case "failedReplacementState":
      return {
        state: failedReplacementState(
          String(p.previous ?? ""), p.phase as never, p.retained === true) ?? null,
      };
    case "isAbandonedClaim":
      return {
        abandoned: isAbandonedLifecycleClaim(
          dateOrNull(p.updatedAtMs), Number(p.nowMs ?? Date.now())),
      };
    case "isLiveSuspending":
      return {
        live: isLiveSuspending({
          state: String(p.state ?? ""), updatedAt: dateOrNull(p.updatedAtMs) }),
      };
    case "hasForeignLease": {
      const leases = ((p.leases as Array<Record<string, unknown>>) ?? []).map((l) => ({
        space_id: String(l.space_id ?? p.spaceId ?? ""),
        computerId: String(l.computerId ?? ""),
        botId: String(l.botId ?? ""),
        runId: String(l.runId ?? ""),
        fence: Number(l.fence ?? 0),
        expiresAtMs: Number(l.expiresAtMs ?? 0),
      }));
      return {
        foreign: hasForeignExecutionLease(leases, {
          space_id: String(p.spaceId ?? leases[0]?.space_id ?? ""),
          computerId: String(p.computerId ?? ""),
          botId: String(p.botId ?? ""),
          nowMs: Number(p.nowMs ?? Date.now()),
        }),
      };
    }
    case "screenLeaseId":
      return {
        screenLeaseId: screenLeaseIdForRun(
          (p.lease as never) ?? null, String(p.runId ?? ""), Number(p.fence ?? 0)),
      };
    case "idlePolicy":
      return {
        sandboxIdleMs: sandboxIdleMs(),
        computerMaxActiveMs: computerMaxActiveMs(),
        unbilledComputerMaxActiveMs: unbilledComputerMaxActiveMs(),
        idleSleepEnabled: computerIdleSleepEnabled(),
        routineSleepNotAfterMs: routineSleepNotAfterMs(Date.now()),
        executionLeaseMs: EXECUTION_LEASE_MS,
      };
    case "mayNeedSleep":
      return {
        mayNeedSleep: mayNeedSleep(
          {
            state: String(p.state ?? ""),
            updatedAtMs: (dateOrNull(p.updatedAtMs) ?? new Date(0)).getTime(),
          },
          Date.now(),
        ),
      };
    default:
      throw Object.assign(new Error(`unknown computer lifecycle op: ${op}`), {
        reason: "method_not_found",
      });
  }
}
