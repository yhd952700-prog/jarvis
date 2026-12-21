// Ops fleet core: the ops-console fleet-view judgement
// (fleet_ids: bot_id falls back to name, then empty;
// fleet_rows: display name falls back to bot_id, pump
// state falls back to paused/idle by the store paused
// fact, probation state falls back to promoted, a
// probation lookup failure means promoted with no level
// and zero pending, row count) as deterministic
// verdicts. This core stores nothing and reads nothing
// -- Python keeps the bot records, pump status, ops
// store and probation lookup as single truth and passes
// typed facts only: truthiness plus identity-encoded
// codes of the str() forms, and paused/taken-over/
// probation-error booleans. Bot ids, bot names, pump
// state text, probation level/pending values, current
// item ids and credentials never cross IPC; the
// passthrough values stay Python-side by row index.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/ops_console.py fleet_view):
// - The rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the
//   Python copy is deleted. Quirks preserved: a falsy
//   bot_id (empty string, 0, None) falls back to the
//   name, a falsy name displays as the bot_id, a falsy
//   pump state displays paused/idle from the store
//   fact even when the pump record exists, and a
//   probation lookup failure is promoted/level-None/
//   pending-0 rather than an error row.
// - Fact encoding is Python-side shape conversion only:
//   each candidate value becomes {truthy, code} where
//   code identity-encodes str(value); the adapter first
//   asks fleet_ids for the bot_id codes (so pump/store
//   lookups key on the judged id, never a Python-side
//   fallback copy), then passes the looked-up facts to
//   fleet_rows. Non-dict bot/pump/probation records
//   raise in the adapter's data access exactly as the
//   old judgement's .get calls did; custom objects
//   with side-effecting __bool__/__str__ are outside
//   the typed surface.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing (the ops console is for the local
//   owner). Sidecar unavailable fails closed in Python:
//   the call raises, no fleet view is fabricated.
//   Bot/pump/store/probation reads and row rendering
//   stay Python over this verdict.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class OpsFleetCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OpsFleetCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OpsFleetCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function codeOf(raw: unknown): number | null {
  return typeof raw === "number" ? raw : null;
}

// A truthiness fact picks its code only when truthy.
function pickedCode(fact: Obj): number | null {
  return fact.truthy === true ? codeOf(fact.code) : null;
}

function fleetIds(params: Obj): Record<string, unknown> {
  const emptyCode = codeOf(params.empty_code);
  const bots = Array.isArray(params.bots) ? params.bots : [];
  const botIdCodes = bots.map((raw) => {
    const bot = asObj(raw);
    return (
      pickedCode(asObj(bot.id)) ?? pickedCode(asObj(bot.name)) ?? emptyCode
    );
  });
  return { bot_id_codes: botIdCodes, error: null };
}

function fleetRows(params: Obj): Record<string, unknown> {
  const pausedCode = codeOf(params.paused_code);
  const idleCode = codeOf(params.idle_code);
  const promotedCode = codeOf(params.promoted_code);
  const rawRows = Array.isArray(params.rows) ? params.rows : [];
  const rows = rawRows.map((raw) => {
    const row = asObj(raw);
    const paused = row.paused === true;
    const probationError = row.probation_error === true;
    return {
      name_code:
        pickedCode(asObj(row.name)) ?? codeOf(row.bot_id_code),
      state_code:
        pickedCode(asObj(row.pump_state)) ??
        (paused ? pausedCode : idleCode),
      probation_state_code: probationError
        ? promotedCode
        : (pickedCode(asObj(row.probation_state)) ?? promotedCode),
      level_from_probation: !probationError,
      pending_from_probation: !probationError,
      paused,
      taken_over: row.taken_over === true,
    };
  });
  return { rows, count: rows.length, error: null };
}

export interface OpsFleetRequest {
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

export function dispatchOpsFleet(
  request: OpsFleetRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.ops_fleet_space_id);
  switch (request.method) {
    case "fleet_ids":
      return fleetIds(params);
    case "fleet_rows":
      return fleetRows(params);
    default:
      return fail(
        "unknown_method",
        `unknown ops fleet method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OpsFleetRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOpsFleet(request),
      }),
    );
  } catch (error) {
    const err = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: err.name,
          message: err.message,
          reason: err.reason,
          params: err.params,
        },
      }),
    );
    process.exitCode = 1;
  }
}
