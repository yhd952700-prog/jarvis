// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Ported from Rakazo packages/adapters/src/computers/computer-wake.ts
// (elie222/rakazo @ 1cf4ae3, Apache-2.0), with planComputerStart
// (@rakazo/db) and toComputerRef (screens/computer-support) injected:
// in JARVIS the Python registry owns the persisted row the planner reads.
import type { ComputerRef } from "./types.ts";

export interface WakeDeps {
  planComputerStart: (computerId: string) => Promise<{ size: string; trial?: boolean }>;
  toComputerRef: (computer: {
    id: string; homeKey: string; kind: string; providerRef: string | null;
  }) => ComputerRef;
}

/**
 * A reference to a running computer that, if a call through it has to wake the machine, starts
 * it at its planned size. Kept out of the screen helpers, which the desktop app bundles without
 * the database.
 */
export async function wakeableComputerRef(
  deps: WakeDeps,
  computer: { id: string; homeKey: string; kind: string; providerRef: string | null },
): Promise<ComputerRef> {
  const { size, trial } = await deps.planComputerStart(computer.id);
  return { ...deps.toComputerRef(computer), startSize: size, ...(trial ? { trial: true } : {}) };
}
