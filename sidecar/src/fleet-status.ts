// Fleet status aggregation judgement core: per-section counts
// (bots by probation state, routines by flag, circuits cooling
// down) and the headline four numbers (running bots, active
// non-terminal ledger tasks, queued tasks, circuits cooling
// down). Deterministic judgement only: this core reads no files
// and stores nothing -- Python keeps every source store as
// single truth, reads the sections, and renders the view. Bot,
// routine and circuit identities never cross IPC: Python sends
// only probation-state / ledger-status integer codes, flags and
// typed counts, so no name, id, user content or credential
// crosses IPC. A section whose source read failed crosses as
// null and contributes zero to the headline, exactly the
// deleted Python degraded-section contract.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/ai/fleet_status.py):
// - The counts and headline contracts are JARVIS's own
//   judgement, moved here verbatim so the fleet view has ONE
//   authority; the Python copies are deleted. Quirks preserved:
//   a degraded (null) section counts as zero in the headline,
//   active tasks are every ledger status outside the terminal
//   set, and section totals count only the rows Python kept.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-integer
//   codes / counts and non-boolean flags are refused (the
//   deleted Python coerced with int()/bool() at extraction;
//   that shaping stays Python-side, the judgement refuses
//   anything else).
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space
//   must match the params Space (enforced in server.ts), and a
//   payload claiming a Space must claim the envelope Space.
//   Report callers are global judgements with no Space of their
//   own, so calls travel under the global_legacy bucket, which
//   grants nothing. Sidecar unavailable fails closed in Python:
//   the fleet call raises -- no view is fabricated locally and
//   no Python fallback decision path runs when the core is
//   down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class FleetStatusCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "FleetStatusCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new FleetStatusCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function code(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value) || value < 0) {
    return fail("fleet_status_invalid", `${name} must be a code`);
  }
  return value;
}

function count(value: unknown, name: string): number {
  // fleet-check: negative/huge counts rode the headline
  // (running_bots -3, active_tasks 1e15+7).
  if (
    typeof value !== "number" ||
    !Number.isInteger(value) ||
    value < 0 ||
    value > 1_000_000_000_000
  ) {
    return fail("fleet_status_invalid", `${name} must be an integer count`);
  }
  return value;
}

function countOrNull(value: unknown, name: string): number | null {
  if (value === null || value === undefined) return null;
  return count(value, name);
}

function flag(value: unknown, name: string): boolean {
  if (typeof value !== "boolean") {
    return fail("fleet_status_invalid", `${name} must be a boolean`);
  }
  return value;
}

function rowsOrNull(value: unknown, name: string): Obj[] | null {
  if (value === null || value === undefined) return null;
  if (!Array.isArray(value) || value.length > 100_000) {
    return fail("fleet_status_invalid", `${name} must be a list or null`);
  }
  return value.map((item) => asObj(item));
}

function codeOrMinusOne(value: unknown, name: string): number {
  return value === -1 ? -1 : code(value, name);
}

function aggregate(params: Obj): Record<string, unknown> {
  const probation = codeOrMinusOne(params.probation_code, "probation_code");
  const supervised = codeOrMinusOne(params.supervised_code, "supervised_code");
  const promoted = codeOrMinusOne(params.promoted_code, "promoted_code");
  const bots = rowsOrNull(params.bots, "bots");
  const routines = rowsOrNull(params.routines, "routines");
  const circuits = rowsOrNull(params.circuits, "circuits");
  const ledger = rowsOrNull(params.ledger, "ledger");
  const pumpRunning = countOrNull(params.pump_running, "pump_running");
  const queueQueued = countOrNull(params.queue_queued, "queue_queued");
  if (!Array.isArray(params.terminal_codes)) {
    return fail("fleet_status_invalid", "terminal_codes must be a list");
  }
  const terminal = new Set(
    params.terminal_codes.map((item) => code(item, "terminal_codes")),
  );
  // fleet-check: colliding probation codes triple-counted one
  // bot; duplicate ledger status rows double-counted active.
  const stateCodes = [probation, supervised, promoted].filter(
    (item) => item !== -1,
  );
  if (new Set(stateCodes).size !== stateCodes.length) {
    return fail("fleet_status_invalid", "probation codes must differ");
  }

  let botsView: Record<string, unknown> | null = null;
  if (bots !== null) {
    let onProbation = 0;
    let supervisedCount = 0;
    let promotedCount = 0;
    for (const row of bots) {
      const state = code(row.state, "bots.state");
      if (state === probation) onProbation += 1;
      if (state === supervised) supervisedCount += 1;
      if (state === promoted) promotedCount += 1;
    }
    botsView = {
      total: bots.length,
      on_probation: onProbation,
      supervised: supervisedCount,
      promoted: promotedCount,
    };
  }

  let routinesView: Record<string, unknown> | null = null;
  if (routines !== null) {
    let enabled = 0;
    let autoPaused = 0;
    let firstRunPending = 0;
    for (const row of routines) {
      if (flag(row.enabled, "routines.enabled")) enabled += 1;
      if (flag(row.auto_paused, "routines.auto_paused")) autoPaused += 1;
      if (flag(row.first_run_pending, "routines.first_run_pending")) {
        firstRunPending += 1;
      }
    }
    routinesView = {
      total: routines.length,
      enabled,
      auto_paused: autoPaused,
      first_run_pending: firstRunPending,
    };
  }

  let circuitsView: Record<string, unknown> | null = null;
  let coolingDown = 0;
  if (circuits !== null) {
    for (const row of circuits) {
      if (flag(row.cooling_down, "circuits.cooling_down")) coolingDown += 1;
    }
    circuitsView = { cooling_down: coolingDown };
  }

  let activeTasks = 0;
  if (ledger !== null) {
    const seenStatus = new Set<number>();
    for (const row of ledger) {
      const status = code(row.status, "ledger.status");
      const value = count(row.count, "ledger.count");
      if (seenStatus.has(status)) {
        return fail(
          "fleet_status_invalid",
          "ledger.status rows must be unique",
        );
      }
      seenStatus.add(status);
      if (!terminal.has(status)) {
        activeTasks += value;
        if (activeTasks > 1_000_000_000_000) {
          return fail(
            "fleet_status_invalid",
            "ledger.count total out of range",
          );
        }
      }
    }
  }

  return {
    bots: botsView,
    routines: routinesView,
    circuits: circuitsView,
    headline: {
      running_bots: pumpRunning ?? 0,
      active_tasks: activeTasks,
      queued_tasks: queueQueued ?? 0,
      circuits_cooling_down: coolingDown,
    },
  };
}

export interface FleetStatusRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchFleetStatus(
  request: FleetStatusRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.fleet_status_space_id);
  switch (request.method) {
    case "aggregate":
      return aggregate(params);
    default:
      return fail(
        "unknown_method",
        `unknown fleet status method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as FleetStatusRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchFleetStatus(request),
      }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
