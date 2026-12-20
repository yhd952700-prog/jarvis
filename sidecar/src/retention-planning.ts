// Retention planning judgement core: the HD-06 retention
// configuration switch parse (JARVIS_RETENTION_POLICY spec ->
// mode + delete horizon) and the capacity-planning estimate /
// threshold warnings, as deterministic verdicts. This core
// stores nothing, deletes nothing and warns only -- Python
// keeps the environment read, the record registry, the
// CapacityReport state (including warning accumulation) and
// the manager as single truth, and passes typed facts only:
// the operator config spec string, record count, average
// record bytes, storage limit, headroom ratio and warn ratio.
// A record id, a hold id, a timestamp, a path and record
// content never cross IPC.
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
// the deleted Python judgement in
// src/kernels/retention/config.py and capacity.py):
// - The planning rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python copy
//   is deleted. Quirks preserved: an empty/unset spec is the
//   NO_DELETE safe default; only DELETE_AFTER_DAYS may carry a
//   ":days" suffix (any other head with a colon is unknown);
//   the head is stripped/upper-cased only on the colon path,
//   the bare path upper-cases the whole stripped text; Python
//   int() shapes for the horizon (surrounding space, sign,
//   leading zeros, single underscores between digits) parse
//   the same; error messages keep the Python wording including
//   repr() quoting and the sorted mode list; capacity estimate
//   floors the average at 1 byte, clamps used bytes at the
//   limit, headroom is 1.0 when unlimited; threshold warnings
//   keep order (headroom first, empty-set second) and Python
//   percent formatting (half-even).
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: a non-string
//   spec, non-integer or unsafe-integer counts/bytes, and
//   non-finite ratios are refused, never silently judged. A
//   horizon written with non-ASCII decimal digits (Python
//   int() accepted them) is refused as malformed -- the
//   fail-closed direction for a delete horizon.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls travel under the global_legacy
//   bucket, which grants nothing (retention is global).
//   Sidecar unavailable fails closed in Python: parse falls
//   back to the NO_DELETE safe default (never a fabricated
//   delete horizon), estimate raises (never fabricated
//   numbers), check_thresholds warns core_unavailable (never
//   a silent all-clear).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class RetentionPlanningCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "RetentionPlanningCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new RetentionPlanningCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const ENV = "JARVIS_RETENTION_POLICY";
const MODE_NAMES = ["ARCHIVE_ONLY", "DELETE_AFTER_DAYS", "NO_DELETE"];
const DELETE_NOTE =
  "DELETE_AFTER_DAYS applies to DERIVATIVE copies only; " +
  "IMMUTABLE_ORIGINAL is never deleted.";

/** Python repr() of a string, for verbatim error messages. */
function pyRepr(value: string): string {
  const quote = value.includes("'") && !value.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of value) {
    if (ch === quote || ch === "\\") out += "\\" + ch;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else out += ch;
  }
  return out + quote;
}

function parseDays(value: string): number {
  const text = value.trim();
  // Python int(): optional sign, ASCII digits, single
  // underscores between digits. Non-ASCII digits refused.
  if (!/^[+-]?\d(?:_?\d)*$/.test(text)) {
    return fail(
      "retention_planning_invalid_spec",
      `${ENV}: DELETE_AFTER_DAYS requires an integer horizon, ` +
        `e.g. 'DELETE_AFTER_DAYS:365' (got ${pyRepr(value)})`,
    );
  }
  const days = Number(text.replaceAll("_", ""));
  if (!Number.isSafeInteger(days)) {
    return fail(
      "retention_planning_invalid_spec",
      `${ENV}: DELETE_AFTER_DAYS requires an integer horizon, ` +
        `e.g. 'DELETE_AFTER_DAYS:365' (got ${pyRepr(value)})`,
    );
  }
  if (days <= 0) {
    return fail(
      "retention_planning_invalid_spec",
      `${ENV}: DELETE_AFTER_DAYS horizon must be positive (got ${days})`,
    );
  }
  return days;
}

function parseSpec(params: Obj): Record<string, unknown> {
  const raw = params.spec;
  if (raw !== null && raw !== undefined && typeof raw !== "string") {
    return fail(
      "retention_planning_invalid",
      "spec must be a string or null",
    );
  }
  const text = (raw ?? "").trim();
  if (!text) {
    return { mode: "NO_DELETE", delete_after_days: null, note: "" };
  }
  if (text.includes(":")) {
    const idx = text.indexOf(":");
    const head = text.slice(0, idx).trim().toUpperCase();
    const tail = text.slice(idx + 1);
    if (head !== "DELETE_AFTER_DAYS") {
      return fail(
        "retention_planning_invalid_spec",
        `${ENV}: unknown mode ${pyRepr(head)} (known: ` +
          `[${MODE_NAMES.map(pyRepr).join(", ")}])`,
      );
    }
    return {
      mode: "DELETE_AFTER_DAYS",
      delete_after_days: parseDays(tail),
      note: DELETE_NOTE,
    };
  }
  const upper = text.toUpperCase();
  if (!MODE_NAMES.includes(upper)) {
    return fail(
      "retention_planning_invalid_spec",
      `${ENV}: unknown mode ${pyRepr(text)} (known: ` +
        `[${MODE_NAMES.map(pyRepr).join(", ")}])`,
    );
  }
  // Bare DELETE_AFTER_DAYS (no horizon) is a known mode in the
  // deleted Python: mode set, horizon null, no note.
  return { mode: upper, delete_after_days: null, note: "" };
}

function reqSafeInt(params: Obj, key: string): number {
  const raw = params[key];
  if (typeof raw !== "number" || !Number.isSafeInteger(raw)) {
    return fail(
      "retention_planning_invalid",
      `${key} must be a safe integer`,
    );
  }
  return raw;
}

function reqFinite(params: Obj, key: string): number {
  const raw = params[key];
  if (typeof raw !== "number" || !Number.isFinite(raw)) {
    return fail(
      "retention_planning_invalid",
      `${key} must be a finite number`,
    );
  }
  return raw;
}

function estimate(params: Obj): Record<string, unknown> {
  const count = reqSafeInt(params, "record_count");
  const avg = reqSafeInt(params, "avg_record_bytes");
  const limit = reqSafeInt(params, "storage_limit_bytes");
  if (count < 0) {
    return fail(
      "retention_planning_invalid",
      "record_count must not be negative",
    );
  }
  const estimated = count * Math.max(avg, 1);
  if (!Number.isSafeInteger(estimated)) {
    return fail(
      "retention_planning_invalid",
      "estimated_bytes exceeds the safe integer range",
    );
  }
  let headroom = 1.0;
  if (limit > 0) {
    const used = Math.min(estimated, limit);
    headroom = Math.max(0.0, (limit - used) / limit);
  }
  return {
    record_count: count,
    estimated_bytes: estimated,
    storage_limit_bytes: limit,
    headroom_ratio: headroom,
  };
}

/** Python format(ratio, ".2%") / ".0%": half-even rounding. */
function formatPercent(ratio: number, digits: number): string {
  const scaled = ratio * 100 * 10 ** digits;
  const floor = Math.floor(scaled);
  const frac = scaled - floor;
  let rounded: number;
  if (frac > 0.5) rounded = floor + 1;
  else if (frac < 0.5) rounded = floor;
  else rounded = floor % 2 === 0 ? floor : floor + 1;
  const value = rounded / 10 ** digits;
  return `${value.toFixed(digits)}%`;
}

function checkThresholds(params: Obj): Record<string, unknown> {
  const limit = reqSafeInt(params, "storage_limit_bytes");
  const headroom = reqFinite(params, "headroom_ratio");
  const count = reqSafeInt(params, "record_count");
  const warnAt = reqFinite(params, "warn_at_ratio");
  const warnings: string[] = [];
  if (limit > 0 && headroom < warnAt) {
    warnings.push(
      `retention storage headroom low: ${formatPercent(headroom, 2)} ` +
        `remaining (warn at ${formatPercent(warnAt, 0)})`,
    );
  }
  if (count === 0) {
    warnings.push("no retained records to estimate");
  }
  return { warnings };
}

export interface RetentionPlanningRequest {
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

export function dispatchRetentionPlanning(
  request: RetentionPlanningRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.retention_planning_space_id);
  switch (request.method) {
    case "parse_spec":
      return parseSpec(params);
    case "estimate":
      return estimate(params);
    case "check_thresholds":
      return checkThresholds(params);
    default:
      return fail(
        "unknown_method",
        `unknown retention planning method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RetentionPlanningRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRetentionPlanning(request),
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
