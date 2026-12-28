// Employee quality judgement core: the employee
// quality judgement of the employees face (status
// counts in first-seen order, terminal/in-progress
// split, completion/failure rates, average
// completed duration with missing-timestamp
// count, attempt total, last-task selection,
// manual retry/takeover rework counts,
// availability and note selection) as a
// deterministic plan. This core stores nothing
// and reads nothing -- Python keeps the task
// ledger as single truth and passes typed facts
// only: status strings, numeric facts (attempt /
// created / started / completed conversion
// outcomes), takeover parse/match booleans and
// the retry count. Employee names, task ids and
// detail_json bodies never cross IPC; Python
// refills the employee name and last-task
// timestamp text locally.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/gateway/employees_ext.py _quality_for):
// the rules are JARVIS's own judgement, moved
// here verbatim so employee quality selection
// has ONE authority; the Python copy is deleted.
// Python numeric semantics are preserved exactly:
// conversion error facts replay in row order
// (attempt before created, completed before
// started), max() keeps the first argument on
// NaN, a falsy last-task stamp (null/0) falls
// back to the next created stamp while NaN is
// truthy, durations clamp at 0.0, rates and the
// average round half-even on the exact binary
// value. The ledger-missing/query-failed
// fail-soft empty face stays Python and does not
// call this core. Sidecar unavailable fails
// closed in Python: no quality verdict is
// fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: quality is read under the account gate
// the gateway owns and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class EmployeeQualityCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EmployeeQualityCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EmployeeQualityCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function pythonError(fact: Obj): never {
  const type = typeof fact.error_type === "string"
    ? fact.error_type
    : "ValueError";
  const message = typeof fact.message === "string"
    ? fact.message
    : "python conversion failed";
  return fail(`python_error_${type}`, message);
}

// Numeric fact value: JSON number, or the strings
// "NaN" / "Infinity" / "-Infinity" for non-finite.
function factNumber(fact: Obj): number {
  const value = fact.value;
  if (typeof value === "number") return value;
  if (value === "NaN") return NaN;
  if (value === "Infinity") return Infinity;
  if (value === "-Infinity") return -Infinity;
  return NaN;
}

function encodeNumber(value: number): unknown {
  if (Number.isNaN(value)) return "NaN";
  if (value === Infinity) return "Infinity";
  if (value === -Infinity) return "-Infinity";
  return value;
}

// Python max(a, b): b wins only when b > a, so a
// NaN first argument sticks and a NaN second loses.
function pyMax(a: number, b: number): number {
  return b > a ? b : a;
}

// Python round(x, digits): round-half-even on the
// exact binary value, returned as a decimal string
// (the adapter's float() of it is the same double
// Python round returns). Non-finite passes through.
function roundDecimal(x: number, digits: number): string {
  if (Number.isNaN(x)) return "nan";
  if (x === Infinity) return "inf";
  if (x === -Infinity) return "-inf";
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, x);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exponent: number;
  if (expBits === 0) {
    mantissa = frac;
    exponent = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exponent = expBits - 1075;
  }
  const scale = 10n ** BigInt(digits);
  const numerator = mantissa * scale;
  let scaled: bigint;
  if (exponent >= 0) {
    scaled = numerator << BigInt(exponent);
  } else {
    const shift = BigInt(-exponent);
    const quotient = numerator >> shift;
    const remainder = numerator - (quotient << shift);
    const half = 1n << (shift - 1n);
    if (remainder > half ||
        (remainder === half && (quotient & 1n) === 1n)) {
      scaled = quotient + 1n;
    } else {
      scaled = quotient;
    }
  }
  const text = scaled.toString().padStart(digits + 1, "0");
  const whole = text.slice(0, -digits);
  const fracDigits = text.slice(-digits).replace(/0+$/, "");
  const body = fracDigits ? `${whole}.${fracDigits}` : whole;
  return negative && scaled !== 0n ? `-${body}` : body;
}

function qualityPlan(params: Obj): Record<string, unknown> {
  const rows = Array.isArray(params.rows) ? params.rows : [];
  const takeovers = Array.isArray(params.takeovers)
    ? params.takeovers
    : [];
  const retryCount = typeof params.retry_count === "number"
    ? params.retry_count
    : 0;

  const statusCounts = new Map<string, number>();
  const durations: number[] = [];
  let durationMissing = 0;
  let attemptSum = 0n;
  let lastTaskAt: number | null = null;

  for (const rawRow of rows) {
    const row = asObj(rawRow);
    const status = typeof row.status === "string" ? row.status : "";
    statusCounts.set(status, (statusCounts.get(status) ?? 0) + 1);

    const attempt = asObj(row.attempt);
    if (attempt.kind === "error") pythonError(attempt);
    attemptSum += BigInt(
      typeof attempt.value === "string" ? attempt.value : "0");

    const created = asObj(row.created);
    if (created.kind === "error") pythonError(created);
    if (created.kind === "float") {
      const value = factNumber(created);
      // Python: max(last_task_at or float(created),
      // float(created)); None and 0.0 are falsy,
      // NaN is truthy.
      const base = lastTaskAt === null || lastTaskAt === 0
        ? value
        : lastTaskAt;
      lastTaskAt = pyMax(base, value);
    }

    if (status === "completed") {
      const started = asObj(row.started);
      const completed = asObj(row.completed);
      if (started.kind === "null" || completed.kind === "null") {
        durationMissing += 1;
      } else {
        // Python evaluates float(completed) first.
        if (completed.kind === "error") pythonError(completed);
        if (started.kind === "error") pythonError(started);
        durations.push(pyMax(
          0.0, factNumber(completed) - factNumber(started)));
      }
    }
  }

  let handedOff = 0;
  for (const rawTakeover of takeovers) {
    const takeover = asObj(rawTakeover);
    if (takeover.kind === "error") pythonError(takeover);
    if (takeover.kind === "match" && takeover.matched === true) {
      handedOff += 1;
    }
  }

  const sample = rows.length;
  const completed = statusCounts.get("completed") ?? 0;
  const failed = statusCounts.get("failed") ?? 0;
  const cancelled = statusCounts.get("cancelled") ?? 0;
  const terminal = completed + failed + cancelled;
  const inProgress = sample - terminal;

  let durationSum = 0;
  for (const duration of durations) durationSum += duration;

  const notes: string[] = [];
  if (!sample) {
    notes.push("该员工还没有可统计的历史任务。");
  }
  if (terminal && durationMissing) {
    notes.push(
      `${durationMissing} 个已完成任务缺少开始/结束时间，` +
      "未计入平均耗时。");
  }
  if (handedOff) {
    notes.push(
      `${handedOff} 个任务已被人工接管，已移出该员工的当前队列；` +
      "接管计入人工返工，其完成率不再算在该员工名下。");
  }

  return {
    available: sample > 0 || handedOff > 0,
    sample,
    status_counts: [...statusCounts.entries()].map(
      ([status, count]) => ({ status, count })),
    completed,
    failed,
    cancelled,
    in_progress: inProgress,
    terminal,
    completion_rate: terminal
      ? roundDecimal(completed / terminal, 4)
      : null,
    failure_rate: terminal
      ? roundDecimal(failed / terminal, 4)
      : null,
    avg_duration_seconds: durations.length
      ? roundDecimal(durationSum / durations.length, 2)
      : null,
    duration_sample: durations.length,
    duration_missing: durationMissing,
    manual_rework_count: retryCount + handedOff,
    manual_retry_count: retryCount,
    takeover_count: handedOff,
    handed_off_count: handedOff,
    auto_retry_attempts: attemptSum.toString(),
    // Python: isoformat only when last_task_at is
    // truthy (not None, not 0.0; NaN is truthy).
    last_task_at: lastTaskAt !== null && lastTaskAt !== 0
      ? { present: true, value: encodeNumber(lastTaskAt) }
      : { present: false, value: null },
    notes,
  };
}

export interface EmployeeQualityRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchEmployeeQuality(
  request: EmployeeQualityRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.employee_quality_space_id);
  switch (request.method) {
    case "quality":
      return qualityPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown employee quality method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EmployeeQualityRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEmployeeQuality(request),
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
