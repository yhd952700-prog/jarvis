// Copyright 2026 Rakazo contributors. Ported from Rakazo
// (elie222/rakazo @ 1cf4ae3) under the Apache License, Version 2.0.
// See src/integrations/rakazo/{LICENSE.txt,NOTICE.txt} and
// THIRD_PARTY_NOTICES.md. Modifications are noted per file.
// Ported from Rakazo packages/adapters/src/computers/computer-replacement.ts
// (elie222/rakazo @ 1cf4ae3, Apache-2.0): error/mode shapes and
// rollbackSuspension verbatim, with the database-retry and logger
// dependencies injected (upstream: @rakazo/db retryWhileDatabaseUnavailable,
// @rakazo/logging getLogger). retireComputer/replaceComputer orchestration
// writes through the Python registry in JARVIS; failedReplacementState
// (the replacement decision core) is ported in computer-recovery.ts.
import { ComputerBusyError } from "./computer-execution-lease.ts";

/** The computer's Space is being deleted, so it takes no maintenance until that ends. */
export class ComputerSpaceDeletingError extends ComputerBusyError {}

export interface RollbackDeps {
  retryWhileDatabaseUnavailable: (
    fn: () => Promise<unknown>,
    opts: { source: string },
  ) => Promise<unknown>;
  logError: (event: string, error: unknown, fields: Record<string, unknown>) => void;
}

/** Only retry a fenced write. A failed rollback must not hide the original failure. */
export async function rollbackSuspension(
  computerId: string,
  release: () => Promise<unknown>,
  deps: RollbackDeps,
) {
  try {
    await deps.retryWhileDatabaseUnavailable(release, { source: "computer.suspension_rollback" });
  } catch (rollbackError) {
    deps.logError("computer.suspension_rollback_failed", rollbackError, {
      "computer.id": computerId,
    });
  }
}

export type ComputerReplaceMode = "recover" | "reset" | "update";
