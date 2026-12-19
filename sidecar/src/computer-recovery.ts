/**
 * JARVIS dual-engine sidecar core: computer recovery transitions + execution
 * lease decisions. Pure logic only — no database, no process state, no I/O
 * except the one-shot stdin/stdout JSON entry at the bottom. The Python side
 * owns persistence and passes state in; this module returns decisions and
 * never becomes a second source of truth.
 *
 * Attribution (Apache License 2.0):
 * Adapted from Rakazo, commit 1cf4ae3349e602973d8212eb30edb941a26698b3,
 * files:
 *   packages/adapters/src/computers/computer-recovery.ts
 *   packages/adapters/src/computers/computer-execution-lease.ts
 *     (pure predicates/constants only; Prisma queries re-expressed as pure
 *      functions over caller-supplied lease snapshots)
 *   packages/core/src/computers/computer-state.ts (RELEASED_CONTROL)
 * computer-lifecycle.ts was audited and NOT ported: it is DB/provider
 * orchestration (provision/replace), not pure logic, and stays Python-side.
 * Rakazo's own NOTICE (OpenMausBot / hermes-official-plugins attributions
 * for its agent-import code) does not apply: none of that code is here.
 * License: https://www.apache.org/licenses/LICENSE-2.0
 * NOTICE registration for the merge: see shard report; root NOTICE.md is
 * owned by the merge line, not edited here.
 *
 * JARVIS adaptations (not upstream):
 * - Every guarded entry requires a non-empty `space_id`; a computer/lease
 *   belonging to another Space is rejected (CrossSpaceError), fail-closed.
 * - assertComputerTransition enforces the legal state graph below; the
 *   upstream functions only ever produce states inside this graph.
 * - dispatchComputerRecovery is the IPC contract surface the sidecar host
 *   (shard A) mounts; dates cross the wire as epoch milliseconds.
 *
 * TypeScript here is erasable-syntax only (interfaces, unions, `as`), so
 * Node 24 runs this file directly with no build step.
 */
import { readFileSync } from "node:fs";
import process from "node:process";
import { pathToFileURL } from "node:url";

export type ComputerState =
  | "booting"
  | "running"
  | "stopped"
  | "suspended"
  | "suspending"
  | "quarantined"
  | "error";

export interface ComputerRef {
  providerRef: string;
  kind: string;
  fresh?: boolean;
  ownConnection?: boolean;
  /** JARVIS: Space that owns this machine, when the caller knows it. */
  space_id?: string;
}

/** No one holds the computer: the holder, its lease and whoever held it are all cleared. */
export const RELEASED_CONTROL = {
  controlHolder: "none",
  controlLeaseId: null,
  controlUserId: null,
  controlLeaseExpiresAt: null,
  controlBotId: null,
} as const;

// ---------------------------------------------------------------------------
// Upstream pure logic (computer-recovery.ts), logic verbatim.
// ---------------------------------------------------------------------------

// Only a later save proves the machine worked again and earns another automatic recovery.
export function damageRecovery(
  computer: { homeRevisionAt: Date | null; autoRecoveredAt: Date | null },
  ref: ComputerRef,
): "quarantine" | "destroy" | "stop" {
  const last = computer.autoRecoveredAt;
  if (last && !(computer.homeRevisionAt && computer.homeRevisionAt > last)) return "quarantine";
  return ref.fresh ? "destroy" : "stop";
}

export function provisionRollback(
  ref: ComputerRef | undefined,
  reconnecting: boolean,
  damaged: boolean,
): ComputerRef | undefined {
  // A failed reconnect does not own the live workspace. Only damage warrants stopping it.
  if (!ref || (reconnecting && !ref.fresh && !damaged)) return undefined;
  return ref;
}

export interface ExistingComputer {
  state: string;
  providerRef: string | null;
  kind: string;
  restorePending: boolean;
  space_id?: string;
}

export interface FailedProvisionInput {
  provisioned: ComputerRef | undefined;
  reconnecting: boolean;
  pendingRevoke: boolean;
  incomplete: boolean;
  damaged: boolean;
  unsafeStop: boolean;
  rollbackFailed: boolean;
  retainForRetry?: boolean;
  reclaimed: boolean;
}

export function failedProvision(existing: ExistingComputer, input: FailedProvisionInput) {
  const { provisioned: ref, reconnecting, incomplete, damaged, unsafeStop, rollbackFailed } = input;
  // A failed cleanup normally leaves a replacement under its cleanup job. Take responsibility
  // for it when there was no live workspace, or when resuming it would be unsafe.
  const kept =
    input.retainForRetry || (rollbackFailed && (!reconnecting || (unsafeStop && ref?.fresh)))
      ? ref
      : undefined;
  const releaseControl = damaged && !rollbackFailed;
  let state: ComputerState;
  if (damaged || ((reconnecting || rollbackFailed) && unsafeStop)) {
    state = "quarantined";
  } else if (
    input.pendingRevoke &&
    ref &&
    !reconnecting &&
    !rollbackFailed &&
    !ref.fresh &&
    ref.providerRef === existing.providerRef &&
    ref.kind === existing.kind &&
    (existing.state === "stopped" || existing.state === "suspended")
  ) {
    // Rollback returned the same guest to sleep with its spent lease.
    state = existing.state as ComputerState;
  } else if (reconnecting && !existing.restorePending && !incomplete) {
    state = "running";
  } else {
    state = "error";
  }
  return {
    kept,
    releaseControl,
    data: {
      state,
      ...(kept
        ? {
            providerRef: kept.providerRef,
            kind: kept.kind,
            ownConnection: kept.ownConnection === true,
            restorePending: needsWorkspaceRestore(existing, kept, input.reclaimed),
          }
        : {}),
      // Never save an incomplete or damaged machine over the stored workspace.
      ...(incomplete || damaged ? { restorePending: true } : {}),
      ...(releaseControl ? RELEASED_CONTROL : {}),
    },
  };
}

// A reclaimed boot may have died partway through restoring even the same machine.
export function needsWorkspaceRestore(
  existing: { providerRef: string | null; kind: string; restorePending: boolean },
  ref: ComputerRef,
  reclaimed: boolean,
): boolean {
  return (
    reclaimed ||
    existing.restorePending ||
    ref.fresh === true ||
    !existing.providerRef ||
    existing.providerRef !== ref.providerRef ||
    existing.kind !== ref.kind
  );
}

export function failedReplacementState(
  previous: string,
  phase: "saving" | "recreating" | "stopped",
  retained: boolean,
): ComputerState | undefined {
  // Once the stop committed, cleanup failures must not resurrect the old machine.
  if (phase === "stopped") return undefined;
  if (retained && (previous === "stopped" || previous === "suspended")) {
    return previous as ComputerState;
  }
  if (previous === "quarantined") return previous as ComputerState;
  if (previous === "running" && phase === "saving") return previous as ComputerState;
  return "error";
}

// ---------------------------------------------------------------------------
// Upstream lease constants/predicates (computer-execution-lease.ts).
// Prisma queries become pure predicates over snapshots Python supplies.
// ---------------------------------------------------------------------------

export const EXECUTION_LEASE_MS = 5 * 60_000;
/**
 * Dedicated / lease-less boots never write an execution-lease row, so this stamp age is the
 * lower bound before reclaim/Reset may treat a lease-less claim as abandoned. Slow dedicated
 * boots past this window stay protected while their run worker lease still heartbeats.
 */
export const BOOT_CLAIM_STALE_MS = EXECUTION_LEASE_MS;

/**
 * Booting and suspending claims newer than an execution-lease TTL are live.
 * Older ones are abandoned: the worker died mid-transition, and Reset or a later
 * provision may reclaim them. Missing stamps fail closed (treated as live).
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

/**
 * Pure form of upstream hasForeignExecutionLease: a live execution lease held
 * by some OTHER bot on this computer (expiresAt > now, botId != caller).
 */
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
 * Pure form of renewComputerExecutionLease / holdComputerExecutionLeaseForTakeover:
 * renewal only lands while the lease is still live (upstream updateMany where
 * expiresAt > now, count === 1). Returns the new expiry, or null when the
 * lease already expired and must not be resurrected. A null lease (dedicated
 * boot) renews trivially upstream; here that is the caller's branch, so this
 * function requires a real snapshot.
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
 * tombstone so the next run for this bot increments its fence. Deleting it
 * resets the fence to 1, which lets a still-open screen session from the
 * previous run reject the new run as stale. Python persists the tombstone.
 */
export function releasedLease(
  lease: ExecutionLeaseSnapshot,
  nowMs: number,
): ExecutionLeaseSnapshot {
  return { ...lease, expiresAtMs: Math.min(lease.expiresAtMs, nowMs) };
}

// ---------------------------------------------------------------------------
// JARVIS Space guard + legal transition graph (adaptation, not upstream).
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

export class IllegalTransitionError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "IllegalTransitionError";
  }
}

export function requireSpaceId(spaceId: unknown): string {
  if (typeof spaceId !== "string" || spaceId.trim() === "") {
    throw new MissingSpaceError();
  }
  return spaceId;
}

export function assertSameSpace(expectedSpaceId: string, actualSpaceId: unknown, what: string): void {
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

/**
 * Legal computer state graph. Same-state writes are idempotent (upstream
 * recovery returns the previous state in several branches). Anything not
 * listed is refused instead of silently persisted by the Python side.
 */
export const COMPUTER_TRANSITIONS: Record<ComputerState, readonly ComputerState[]> = {
  booting: ["booting", "running", "stopped", "suspended", "quarantined", "error"],
  running: ["running", "suspending", "stopped", "quarantined", "error", "booting"],
  suspending: ["suspending", "suspended", "running", "quarantined", "error"],
  suspended: ["suspended", "booting", "stopped", "quarantined", "error"],
  stopped: ["stopped", "booting", "quarantined", "error"],
  quarantined: ["quarantined", "booting", "stopped", "error"],
  error: ["error", "booting", "stopped", "quarantined"],
};

export function isComputerState(value: unknown): value is ComputerState {
  return typeof value === "string" && value in COMPUTER_TRANSITIONS;
}

export function assertComputerTransition(input: {
  space_id: string;
  computer_space_id?: string;
  from: string;
  to: string;
}): { space_id: string; from: ComputerState; to: ComputerState } {
  const spaceId = requireSpaceId(input.space_id);
  assertSameSpace(spaceId, input.computer_space_id, "computer");
  if (!isComputerState(input.from) || !isComputerState(input.to)) {
    throw new IllegalTransitionError(
      `unknown computer state in transition ${String(input.from)} -> ${String(input.to)}`,
    );
  }
  if (!COMPUTER_TRANSITIONS[input.from].includes(input.to)) {
    throw new IllegalTransitionError(
      `illegal computer transition ${input.from} -> ${input.to}`,
    );
  }
  return { space_id: spaceId, from: input.from, to: input.to };
}

/** Guarded failedProvision: Space-checked, and the decided state must be a legal transition. */
export function guardedFailedProvision(
  spaceId: string,
  existing: ExistingComputer,
  input: FailedProvisionInput,
) {
  const space = requireSpaceId(spaceId);
  assertSameSpace(space, existing.space_id, "computer");
  if (input.provisioned) assertSameSpace(space, input.provisioned.space_id, "provisioned computer");
  const result = failedProvision(existing, input);
  assertComputerTransition({
    space_id: space,
    computer_space_id: existing.space_id,
    from: existing.state,
    to: result.data.state,
  });
  return result;
}

// ---------------------------------------------------------------------------
// IPC dispatch contract. Request: { method, space_id, params }.
// Dates are epoch ms on the wire; undefined becomes null in results.
// ---------------------------------------------------------------------------

export interface ComputerRecoveryRequest {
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

function dateOrNull(value: unknown): Date | null {
  return typeof value === "number" ? new Date(value) : null;
}

export function dispatchComputerRecovery(request: ComputerRecoveryRequest): unknown {
  const spaceId = requireSpaceId(request?.space_id);
  const params = asRecord(request.params ?? {}, "params");
  switch (request.method) {
    case "damage_recovery": {
      const computer = asRecord(params.computer, "params.computer");
      assertSameSpace(spaceId, computer.space_id, "computer");
      const ref = asRecord(params.ref, "params.ref") as unknown as ComputerRef;
      assertSameSpace(spaceId, ref.space_id, "computer");
      return {
        decision: damageRecovery(
          {
            homeRevisionAt: dateOrNull(computer.homeRevisionAtMs),
            autoRecoveredAt: dateOrNull(computer.autoRecoveredAtMs),
          },
          ref,
        ),
      };
    }
    case "provision_rollback": {
      const ref = (params.ref ?? undefined) as ComputerRef | undefined;
      if (ref) assertSameSpace(spaceId, ref.space_id, "computer");
      const rollback = provisionRollback(
        ref,
        params.reconnecting === true,
        params.damaged === true,
      );
      return { rollback: rollback ?? null };
    }
    case "failed_provision": {
      const existing = asRecord(params.existing, "params.existing") as unknown as ExistingComputer;
      const input = asRecord(params.input, "params.input") as unknown as FailedProvisionInput;
      const result = guardedFailedProvision(spaceId, existing, input);
      return { kept: result.kept ?? null, releaseControl: result.releaseControl, data: result.data };
    }
    case "needs_workspace_restore": {
      const existing = asRecord(params.existing, "params.existing") as unknown as ExistingComputer;
      assertSameSpace(spaceId, existing.space_id, "computer");
      const ref = asRecord(params.ref, "params.ref") as unknown as ComputerRef;
      assertSameSpace(spaceId, ref.space_id, "computer");
      return { restorePending: needsWorkspaceRestore(existing, ref, params.reclaimed === true) };
    }
    case "failed_replacement_state": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      const state = failedReplacementState(
        String(params.previous),
        params.phase as "saving" | "recreating" | "stopped",
        params.retained === true,
      );
      if (state !== undefined) {
        assertComputerTransition({
          space_id: spaceId,
          computer_space_id: params.computer_space_id as string | undefined,
          from: String(params.previous),
          to: state,
        });
      }
      return { state: state ?? null };
    }
    case "assert_transition": {
      return assertComputerTransition({
        space_id: spaceId,
        computer_space_id: params.computer_space_id as string | undefined,
        from: String(params.from),
        to: String(params.to),
      });
    }
    case "lease_check": {
      const leases = (params.leases ?? []) as ExecutionLeaseSnapshot[];
      const query = {
        space_id: spaceId,
        computerId: String(params.computerId),
        botId: String(params.botId),
        nowMs: typeof params.nowMs === "number" ? params.nowMs : Date.now(),
      };
      const own = (params.own ?? null) as { runId: string; fence: number } | null;
      return {
        hasForeignLease: hasForeignExecutionLease(leases, query),
        heldByNobodyElse: heldByNobodyElse(leases, own, query),
      };
    }
    case "lease_renew": {
      const lease = asRecord(params.lease, "params.lease") as unknown as ExecutionLeaseSnapshot;
      assertSameSpace(spaceId, lease.space_id, "lease");
      const nowMs = typeof params.nowMs === "number" ? params.nowMs : Date.now();
      return {
        expiresAtMs: leaseRenewalExpiry(lease, nowMs, params.holdForTakeover === true),
      };
    }
    case "lease_release": {
      const lease = asRecord(params.lease, "params.lease") as unknown as ExecutionLeaseSnapshot;
      assertSameSpace(spaceId, lease.space_id, "lease");
      const nowMs = typeof params.nowMs === "number" ? params.nowMs : Date.now();
      return { lease: releasedLease(lease, nowMs) };
    }
    case "lifecycle_claim": {
      assertSameSpace(spaceId, params.computer_space_id, "computer");
      const updatedAt = dateOrNull(params.updatedAtMs);
      const nowMs = typeof params.nowMs === "number" ? params.nowMs : Date.now();
      return {
        abandoned: isAbandonedLifecycleClaim(updatedAt, nowMs),
        liveSuspending: isLiveSuspending({
          state: String(params.state),
          updatedAt,
        }),
        leaseMs: EXECUTION_LEASE_MS,
        bootClaimStaleMs: BOOT_CLAIM_STALE_MS,
      };
    }
    default:
      throw new Error(`unknown computer recovery method: ${String(request.method)}`);
  }
}

// One-shot JSON entry: `echo '<request>' | node sidecar/src/computer-recovery.ts`
// prints { ok: true, result } or { ok: false, error: { name, message } }.
// The persistent sidecar host imports dispatchComputerRecovery instead and
// owns process lifecycle/IPC; this entry exists so the contract is runnable
// and testable before/without that host. It holds no state between calls.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as ComputerRecoveryRequest;
    process.stdout.write(JSON.stringify({ ok: true, result: dispatchComputerRecovery(request) }));
  } catch (error) {
    const err = error as Error;
    process.stdout.write(
      JSON.stringify({ ok: false, error: { name: err.name, message: err.message } }),
    );
    process.exitCode = 1;
  }
}
