// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Ported verbatim (pure decision core) from Rakazo
// packages/adapters/src/computers/computer-execution-lease.ts
// (elie222/rakazo @ 1cf4ae3, Apache-2.0). The Prisma-backed acquire /
// renew / release / wait functions stay upstream-shaped orchestration:
// in JARVIS the Python ComputerLeaseRegistry SQLite table is the single
// persistent truth and performs those writes; this module owns the
// lease timing/fencing decisions both engines share. ClientError and
// COMPUTER_BUSY_ERROR are local stand-ins for @rakazo/core /
// @rakazo/contracts with the same constructor shape.
import { screenLeaseId } from "./screen-lease.ts";

export class ClientError extends Error {
  readonly code: string;
  readonly errorCode: string;
  constructor(code: string, message: string, errorCode: string) {
    super(message);
    this.code = code;
    this.errorCode = errorCode;
    this.name = "ClientError";
  }
}
export const COMPUTER_BUSY_ERROR = "computer_busy";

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
  now = Date.now(),
): boolean {
  return updatedAt instanceof Date && now - updatedAt.getTime() >= BOOT_CLAIM_STALE_MS;
}

export function isLiveSuspending(computer: { state: string; updatedAt?: Date | null }): boolean {
  return computer.state === "suspending" && !isAbandonedLifecycleClaim(computer.updatedAt);
}

/**
 * "Nobody but us holds this computer."
 *
 * Whoever moves a computer to "booting" holds its execution lease for the whole provision,
 * renewed on the run heartbeat, so a booting row whose only live lease is our own belongs to
 * a worker that died between the claim and its own failure handler. Without reclaiming it the
 * computer stays wedged and every run on its bot retries forever.
 *
 * Used only when claiming an abandoned "booting" row. End-of-boot writes fence on the claim
 * stamp (updatedAt) instead: fencing them with this predicate too would let a second Team bot
 * lease that appears mid-provision block both activation and the failure write, leave the row
 * stuck in "booting", and destroy the valid winner's sandbox. A lease that merely expired
 * without being taken still passes, so a slow manual boot that never heartbeats keeps working.
 *
 * When screenLeaseId is absent, require that no live execution lease exists at all. Booting
 * reclaim compare-and-swaps the pre-wait updatedAt so two lease-less callers cannot both
 * match even if one re-reads the other's claim stamp during the boot wait.
 */
export function heldByNobodyElse(lease: { ownerId: string; fence: number } | null) {
  return {
    executionLeases: {
      none: {
        expiresAt: { gt: new Date() },
        ...(lease ? { NOT: { runId: lease.ownerId, fence: lease.fence } } : {}),
      },
    },
  };
}

export class ComputerBusyError extends ClientError {
  constructor(message = "Computer is busy") {
    super("CONFLICT", message, COMPUTER_BUSY_ERROR);
    this.name = "ComputerBusyError";
  }
}

export interface ComputerExecutionLease {
  computerId: string;
  botId: string;
  runId: string;
  fence: number;
}

export function screenLeaseIdForRun(
  lease: Pick<ComputerExecutionLease, "runId" | "fence"> | null,
  runId: string,
  fence = 0,
): string {
  return screenLeaseId(lease?.runId ?? runId, lease?.fence ?? fence);
}

/** Foreign live lease decision (upstream hasForeignExecutionLease query
 * shape): a live lease held by some OTHER bot on this computer. */
export function hasForeignExecutionLease(
  leases: Array<{ computerId: string; botId: string; expiresAtMs: number }>,
  computerId: string,
  botId: string,
  nowMs = Date.now(),
): boolean {
  return leases.some(
    (l) => l.computerId === computerId && l.botId !== botId && l.expiresAtMs > nowMs,
  );
}
