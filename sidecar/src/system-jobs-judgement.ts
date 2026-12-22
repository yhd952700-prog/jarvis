// System jobs judgement core: the deterministic
// verdicts behind the system periodic job slot
// surface (src/tasks/system_jobs.py) -- the
// naive/aware UTC branch, recovery slot floor
// division and int conversion, slot start product,
// job key prefixes, next daily UTC run (audit
// 03:30 / redteam 04:10, exact-time rolls to next
// day), and the handler self-renewal derivations
// (next slot max, own-date next run max). This
// core stores nothing and reads nothing -- Python
// keeps the datetime probes (tzinfo / replace /
// astimezone / timestamp / date / isoformat /
// fromtimestamp conversion), the scheduler, the
// job bodies and audit (data plane), passing typed
// facts only (probe error presence, numeric facts,
// comparison truthiness); a probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (5-minute recovery slot, daily audit/redteam
// chains); a core outage fails closed and no slot
// or next run is fabricated, so a chain stalls
// loudly instead of double-seeding.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/
// SSPL code in these paths. See sidecar/NOTICE.md
// and compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/tasks/system_jobs.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// system job slot judgement has ONE authority;
// the Python copy is deleted. Quirks preserved:
// naive datetimes are read as UTC, aware ones
// converted; the slot is int(timestamp //
// interval) with Python float floor-division
// semantics (zero interval refuses, NaN/infinity
// int conversion refuses with the old error
// shape); a daily target exactly at HH:MM rolls
// to the next day (<=, not <); the recovery
// self-renewal takes max(current slot + 1, own
// slot + 1) so an early/clock-skewed run cannot
// re-seed its own key and kill the chain; the
// daily self-renewal takes max(next HH:MM, own
// target date + 1 day at HH:MM), an unparsable
// own target date is swallowed (ValueError only)
// and falls back to the now-derived run, other
// probe errors propagate. Non-standard numeric
// operands (Decimal/Fraction/str/evil objects)
// keep their Python operator probes locally; this
// core selects the error source and the int
// conversion verdict for their results.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (system jobs are
// owner-global, space_id=NULL rows; no Space data
// crosses); a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SystemJobsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SystemJobsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SystemJobsCoreError(reason, message, params);
}

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function hasError(params: Record<string, unknown>, key: string): boolean {
  return typeof params[key] === "string" && params[key] !== "";
}

function raiseSource(source: string): Record<string, unknown> {
  return { action: "raise", source };
}

function raiseError(
  errorType: string,
  message: string,
): Record<string, unknown> {
  return { action: "raise_error", error_type: errorType, message };
}

// Numeric fact: {kind:"int", value:"<decimal>"} |
// {kind:"float", value:<number>} | {kind:"nan"} |
// {kind:"inf"} | {kind:"neg_inf"}.
type NumFact =
  | { kind: "int"; value: bigint }
  | { kind: "float"; value: number };

function parseFact(raw: unknown): NumFact | null {
  const fact = asObj(raw);
  if (fact.kind === "int" && typeof fact.value === "string") {
    try {
      return { kind: "int", value: BigInt(fact.value) };
    } catch {
      return null;
    }
  }
  if (fact.kind === "float" && typeof fact.value === "number") {
    return { kind: "float", value: fact.value };
  }
  if (fact.kind === "nan") return { kind: "float", value: NaN };
  if (fact.kind === "inf") return { kind: "float", value: Infinity };
  if (fact.kind === "neg_inf") return { kind: "float", value: -Infinity };
  return null;
}

function factOut(fact: NumFact): Record<string, unknown> {
  if (fact.kind === "int") {
    return { kind: "int", value: fact.value.toString() };
  }
  if (Number.isNaN(fact.value)) return { kind: "nan" };
  if (fact.value === Infinity) return { kind: "inf" };
  if (fact.value === -Infinity) return { kind: "neg_inf" };
  return { kind: "float", value: fact.value };
}

// Python int -> float conversion: overflow refuses.
function intToFloat(value: bigint): number | null {
  const converted = Number(value);
  return Number.isFinite(converted) ? converted : null;
}

// CPython float_floor_div semantics.
function floatFloorDiv(a: number, b: number): number {
  const mod = a % b;
  let div = (a - mod) / b;
  if (mod) {
    if (b < 0 !== mod < 0) {
      div -= 1.0;
    }
  }
  if (div) {
    const floordiv = Math.floor(div);
    if (div - floordiv > 0.5) {
      return floordiv + 1.0;
    }
    return floordiv;
  }
  // div is 0, -0, NaN or +-Infinity: CPython keeps
  // the sign of a zero quotient (a / b) and passes
  // NaN/Infinity through the floor step unchanged
  // in effect; int() verdicts below refuse them.
  return div;
}

// int(float) verdict: NaN/infinity refuse with the
// old Python error shape, else trunc toward zero.
function intFromFloat(
  value: number,
): Record<string, unknown> {
  if (Number.isNaN(value)) {
    return raiseError(
      "ValueError",
      "cannot convert float NaN to integer",
    );
  }
  if (!Number.isFinite(value)) {
    return raiseError(
      "OverflowError",
      "cannot convert float infinity to integer",
    );
  }
  return { action: "slot", value: BigInt(Math.trunc(value)).toString() };
}

function asUtcOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "tzinfo_error")) return raiseSource("tzinfo");
  return params.tzinfo_none === true
    ? { action: "replace" }
    : { action: "astimezone" };
}

function slotOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "timestamp_error")) {
    return raiseSource("timestamp");
  }
  if (params.mode === "probed") {
    if (hasError(params, "floordiv_error")) {
      return raiseSource("floordiv");
    }
    const result = parseFact(params.result);
    if (result !== null) {
      return result.kind === "int"
        ? { action: "slot", value: result.value.toString() }
        : intFromFloat(result.value);
    }
    if (hasError(params, "int_error")) return raiseSource("int");
    if (typeof params.int_value === "string") {
      return { action: "slot", value: params.int_value };
    }
    return fail("bad_params", "probed slot result missing");
  }
  const ts = parseFact(params.ts);
  const interval = parseFact(params.interval);
  if (ts === null || interval === null) {
    return fail("bad_params", "slot numeric facts missing");
  }
  if (ts.kind === "int" && interval.kind === "int") {
    if (interval.value === 0n) {
      return raiseError(
        "ZeroDivisionError",
        "integer division or modulo by zero",
      );
    }
    let quotient = ts.value / interval.value;
    const remainder = ts.value % interval.value;
    if (remainder !== 0n && (remainder < 0n) !== (interval.value < 0n)) {
      quotient -= 1n;
    }
    return { action: "slot", value: quotient.toString() };
  }
  const a = ts.kind === "int" ? intToFloat(ts.value) : ts.value;
  const b =
    interval.kind === "int" ? intToFloat(interval.value) : interval.value;
  if (a === null || b === null) {
    return raiseError(
      "OverflowError",
      "int too large to convert to float",
    );
  }
  if (b === 0) {
    return raiseError(
      "ZeroDivisionError",
      "float floor division by zero",
    );
  }
  return intFromFloat(floatFloorDiv(a, b));
}

function slotStartOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (params.mode === "probed") {
    if (hasError(params, "mul_error")) return raiseSource("mul");
    return { action: "fromtimestamp_probed" };
  }
  const slot = parseFact(params.slot);
  const interval = parseFact(params.interval);
  if (slot === null || interval === null) {
    return fail("bad_params", "slot start numeric facts missing");
  }
  if (slot.kind === "int" && interval.kind === "int") {
    return {
      action: "fromtimestamp",
      value: factOut({ kind: "int", value: slot.value * interval.value }),
    };
  }
  const a = slot.kind === "int" ? intToFloat(slot.value) : slot.value;
  const b =
    interval.kind === "int" ? intToFloat(interval.value) : interval.value;
  if (a === null || b === null) {
    return raiseError(
      "OverflowError",
      "int too large to convert to float",
    );
  }
  return {
    action: "fromtimestamp",
    value: factOut({ kind: "float", value: a * b }),
  };
}

const JOB_PREFIXES: Record<string, string> = {
  recovery: "jarvis.system.recovery_scan",
  audit: "jarvis.system.audit_reconciliation",
  redteam: "jarvis.system.redteam_selfcheck",
};

const DAILY_PLANS: Record<string, { hour: number; minute: number }> = {
  audit: { hour: 3, minute: 30 },
  redteam: { hour: 4, minute: 10 },
};

function jobKeyOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const prefix = JOB_PREFIXES[String(params.kind)];
  if (!prefix) return fail("bad_params", `unknown job kind: ${String(params.kind)}`);
  return { prefix };
}

function dailyPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  const plan = DAILY_PLANS[String(params.kind)];
  if (!plan) return fail("bad_params", `unknown job kind: ${String(params.kind)}`);
  return { hour: plan.hour, minute: plan.minute };
}

function nextRunPlanOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  return { source: params.now_present === true ? "given" : "clock" };
}

function nextRunOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "replace_error")) return raiseSource("replace");
  if (hasError(params, "cmp_error")) return raiseSource("cmp");
  return params.target_le_current === true
    ? { action: "add_day" }
    : { action: "return" };
}

function nextSlotOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (typeof params.base_slot !== "string") {
    return fail("bad_params", "base_slot missing");
  }
  let next: bigint;
  try {
    next = BigInt(params.base_slot) + 1n;
  } catch {
    return fail("bad_params", "base_slot not an integer");
  }
  if (params.slot_present !== true) {
    return { action: "slot", value: next.toString() };
  }
  if (hasError(params, "int_error")) return raiseSource("int");
  if (typeof params.own_slot !== "string") {
    return fail("bad_params", "own_slot missing");
  }
  let own: bigint;
  try {
    own = BigInt(params.own_slot) + 1n;
  } catch {
    return fail("bad_params", "own_slot not an integer");
  }
  return {
    action: "slot",
    value: (own > next ? own : next).toString(),
  };
}

function dailyNextOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "bool_error")) return raiseSource("bool");
  if (params.target_truthy !== true) return { action: "return_base" };
  if (hasError(params, "str_error")) return raiseSource("str");
  // Old try/except ValueError around fromisoformat().date():
  // ValueError is swallowed (own=None, base stands), any
  // other probe error propagates.
  for (const source of ["parse", "date"]) {
    const errorType = params[`${source}_error`];
    if (typeof errorType === "string" && errorType !== "") {
      return errorType === "ValueError"
        ? { action: "return_base" }
        : raiseSource(source);
    }
  }
  if (hasError(params, "fields_error")) return raiseSource("fields");
  if (hasError(params, "own_next_error")) {
    return raiseSource("own_next");
  }
  if (hasError(params, "cmp_error")) return raiseSource("cmp");
  return params.own_next_gt_base === true
    ? { action: "return_own" }
    : { action: "return_base" };
}

export interface SystemJobsRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchSystemJobs(
  request: SystemJobsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.system_jobs_space_id);
  switch (request.method) {
    case "as_utc":
      return asUtcOp(params);
    case "slot":
      return slotOp(params);
    case "slot_start":
      return slotStartOp(params);
    case "job_key":
      return jobKeyOp(params);
    case "daily_plan":
      return dailyPlanOp(params);
    case "next_run_plan":
      return nextRunPlanOp(params);
    case "next_run":
      return nextRunOp(params);
    case "next_slot":
      return nextSlotOp(params);
    case "daily_next":
      return dailyNextOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown system jobs method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SystemJobsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSystemJobs(request),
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
