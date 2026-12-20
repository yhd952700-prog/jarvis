// L10K benchmark judgement core: register validation, record
// anti-cheat verdict order (unknown / trivial / duplicate /
// invalid value), VHL ratio, and baseline aggregation with
// main vs held-out isolation. Deterministic judgement only:
// this core reads no files and stores nothing -- Python keeps
// the registry state, deterministic id allocation and the
// append-only audit trail as single truth. Only level codes,
// flags and numeric facts cross IPC -- never a task name, an
// id, user content or a credential.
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
// the deleted Python judgement in src/ai/l10k.py):
// - The anti-cheat contracts are JARVIS's own judgement, moved
//   here verbatim so the benchmark has ONE authority; the
//   Python copy is deleted. Quirks preserved: register checks
//   run level -> weight -> name; record refusals run unknown ->
//   trivial -> duplicate -> invalid value; compute_vhl checks
//   human_minutes first (<= 0 returns 0.0, never a fabricated
//   ratio) before refusing negative verified_units; held-out
//   tasks aggregate into their own bucket and by_level, never
//   into headline main.
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-finite
//   numbers and malformed task facts are refused.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: the call
//   raises -- no verdict is fabricated locally and no Python
//   fallback decision path runs when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";
export const KNOWN_LEVELS = ["trivial", "easy", "medium", "hard", "expert"];

export class L10kBenchmarkCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "L10kBenchmarkCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new L10kBenchmarkCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function finiteValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("l10k_invalid", `${name} must be a finite number`);
  }
  return value;
}

function nullableFinite(value: unknown, name: string): number | null {
  if (value === null || value === undefined) return null;
  return finiteValue(value, name);
}

function intValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("l10k_invalid", `${name} must be an integer`);
  }
  return value;
}

function register(params: Obj): Record<string, unknown> {
  const levelCode = intValue(params.level_code, "level_code");
  const weight = finiteValue(params.weight, "weight");
  if (levelCode < 0 || levelCode >= KNOWN_LEVELS.length) {
    return { valid: false, code: "unknown_level" };
  }
  if (weight <= 0) return { valid: false, code: "weight_not_positive" };
  if (params.name_present !== true) {
    return { valid: false, code: "name_empty" };
  }
  return { valid: true, code: null };
}

function record(params: Obj): Record<string, unknown> {
  if (params.known !== true) {
    return { counted: false, reason: "unknown_task_id", weighted_value: null };
  }
  const levelCode = intValue(params.level_code, "level_code");
  if (KNOWN_LEVELS[levelCode] === "trivial") {
    return {
      counted: false,
      reason: "trivial_level_not_counted",
      weighted_value: null,
    };
  }
  if (params.already_recorded === true) {
    return {
      counted: false,
      reason: "duplicate_record_rejected",
      weighted_value: null,
    };
  }
  const value = nullableFinite(params.verified_value, "verified_value");
  if (params.value_is_number !== true || value === null || value <= 0) {
    return {
      counted: false,
      reason: "invalid_verified_value",
      weighted_value: null,
    };
  }
  const weight = finiteValue(params.weight, "weight");
  return { counted: true, reason: null, weighted_value: value * weight };
}

function vhl(params: Obj): Record<string, unknown> {
  const verifiedUnits = nullableFinite(
    params.verified_units,
    "verified_units",
  );
  const humanMinutes = nullableFinite(params.human_minutes, "human_minutes");
  if (humanMinutes === null || humanMinutes <= 0) {
    return { vhl: 0.0, code: null };
  }
  if (verifiedUnits === null || verifiedUnits < 0) {
    return { vhl: null, code: "verified_units_negative" };
  }
  return { vhl: verifiedUnits / humanMinutes, code: null };
}

interface Bucket {
  task_count: number;
  verified_units: number;
  weighted_units: number;
}

function baseline(params: Obj): Record<string, unknown> {
  const rawTasks = params.tasks;
  if (!Array.isArray(rawTasks)) {
    return fail("l10k_invalid", "tasks must be an array");
  }
  const main: Bucket = { task_count: 0, verified_units: 0.0, weighted_units: 0.0 };
  const held: Bucket = { task_count: 0, verified_units: 0.0, weighted_units: 0.0 };
  const levels: Record<string, Bucket & {
    held_out_verified_units: number;
    held_out_weighted_units: number;
  }> = {};
  let fixedCount = 0;
  for (const raw of rawTasks) {
    const task = asObj(raw);
    const levelCode = intValue(task.level_code, "level_code");
    const level = KNOWN_LEVELS[levelCode];
    if (level === undefined) {
      return fail("l10k_invalid", "level_code out of range");
    }
    const weight = finiteValue(task.weight, "weight");
    if (task.fixed === true) fixedCount += 1;
    const value = nullableFinite(task.recorded_value, "recorded_value");
    if (value === null) continue;
    const weighted = value * weight;
    const bucket = task.held_out === true ? held : main;
    bucket.task_count += 1;
    bucket.verified_units += value;
    bucket.weighted_units += weighted;
    let lvl = levels[level];
    if (!lvl) {
      lvl = {
        task_count: 0,
        verified_units: 0.0,
        weighted_units: 0.0,
        held_out_verified_units: 0.0,
        held_out_weighted_units: 0.0,
      };
      levels[level] = lvl;
    }
    lvl.task_count += 1;
    lvl.verified_units += value;
    lvl.weighted_units += weighted;
    if (task.held_out === true) {
      lvl.held_out_verified_units += value;
      lvl.held_out_weighted_units += weighted;
    }
  }
  return {
    fixed_task_count: fixedCount,
    main,
    held_out: held,
    levels,
    total_registered_tasks: intValue(params.total_registered, "total_registered"),
    total_recorded_tasks: intValue(params.total_recorded, "total_recorded"),
    audit_count: intValue(params.audit_count, "audit_count"),
  };
}

export interface L10kBenchmarkRequest {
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

export function dispatchL10kBenchmark(
  request: L10kBenchmarkRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.l10k_benchmark_space_id);
  switch (request.method) {
    case "register":
      return register(params);
    case "record":
      return record(params);
    case "vhl":
      return vhl(params);
    case "baseline":
      return baseline(params);
    default:
      return fail(
        "unknown_method",
        `unknown l10k benchmark method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as L10kBenchmarkRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchL10kBenchmark(request),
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
