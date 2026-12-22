// Cost anomaly daily job judgement core: the
// deterministic verdicts behind the daily cost
// anomaly scan chain (src/tasks/
// cost_anomaly_job.py) -- the naive/aware UTC
// branch, the daily slot floor division and int
// conversion, the job key prefix, the next-slot
// +1 start and run_at <= naive_now roll-forward,
// the enqueue/seed plan, the summary shape and
// audit event/status, and the seed job_id int
// conversion. This core stores nothing and reads
// nothing -- Python keeps the datetime probes
// (tzinfo / replace / astimezone / timestamp /
// fromtimestamp / comparison / isoformat), the
// scheduler, the usage rows, the scan/pause body
// (its judgement is the existing cost.anomaly TS
// core) and the audit ledger (data plane),
// passing typed facts only (probe error presence,
// numeric facts, truthiness, counts); tier /
// actions / error text never cross, they are
// refilled locally. A probe exception is
// re-raised locally from the source this core
// selects in the old evaluation order. Cold path
// (one daily chain); a core outage fails closed
// and no slot, run_at or job key is fabricated,
// so the chain stalls loudly instead of
// double-seeding or guessing a pause summary.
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
// in src/tasks/cost_anomaly_job.py): the rules
// are JARVIS's own judgement, moved here verbatim
// so daily cost-anomaly slot judgement has ONE
// authority; the Python copy is deleted. Quirks
// preserved: naive datetimes are read as UTC,
// aware ones keep their own tzinfo for the slot
// timestamp and are converted to naive UTC only
// for the roll-forward comparison; the slot is
// int(timestamp // 86400.0) with Python float
// floor-division semantics (NaN/infinity int
// conversion refuses with the old error shape);
// the next slot starts at slot + 1 and rolls
// forward while run_at <= naive_now (<=, not <);
// the handler enqueues the next day BEFORE
// scanning so a scan failure cannot break the
// chain; anomalies counts len(report anomalies
// or []) and actions falls back to [] when
// falsy; the seed returns int(job_id). Non-
// standard numeric operands (Decimal/Fraction/
// str/evil objects) keep their Python operator
// probes locally; this core selects the error
// source and the int conversion verdict for
// their results.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (the daily job is
// owner-global, space_id=NULL rows; no Space
// data crosses); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CostAnomalyJobCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CostAnomalyJobCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CostAnomalyJobCoreError(reason, message, params);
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

const INTERVAL_SECONDS = 86400;
const JOB_NAME = "jarvis.cost_anomaly.daily";
const AUDIT_EVENT = "local_scheduler.cost_anomaly.daily";

// Numeric fact: {kind:"int", value:"<decimal>"} |
// {kind:"bool", value:<boolean>} |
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
  if (fact.kind === "bool" && typeof fact.value === "boolean") {
    return { kind: "int", value: fact.value ? 1n : 0n };
  }
  if (fact.kind === "float" && typeof fact.value === "number") {
    return { kind: "float", value: fact.value };
  }
  if (fact.kind === "nan") return { kind: "float", value: NaN };
  if (fact.kind === "inf") return { kind: "float", value: Infinity };
  if (fact.kind === "neg_inf") return { kind: "float", value: -Infinity };
  return null;
}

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
  return div;
}

function intFromFloat(value: number): Record<string, unknown> {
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
  return { action: "value", value: BigInt(Math.trunc(value)).toString() };
}

function awareBranchOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "tzinfo_error")) return raiseSource("tzinfo");
  return params.tzinfo_none === true
    ? { action: "replace" }
    : { action: "given" };
}

function naiveBranchOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "tzinfo_error")) return raiseSource("tzinfo");
  return params.tzinfo_none === true
    ? { action: "given" }
    : { action: "astimezone" };
}

function slotOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "replace_error")) return raiseSource("replace");
  if (hasError(params, "timestamp_error")) {
    return raiseSource("timestamp");
  }
  if (params.mode === "probed") {
    if (hasError(params, "floordiv_error")) {
      return raiseSource("floordiv");
    }
    const result = parseFact(params.result);
    if (result !== null) {
      const verdict =
        result.kind === "int"
          ? { action: "value", value: result.value.toString() }
          : intFromFloat(result.value);
      return verdict.action === "value"
        ? { action: "slot", value: verdict.value }
        : verdict;
    }
    if (hasError(params, "int_error")) return raiseSource("int");
    if (typeof params.int_value === "string") {
      return { action: "slot", value: params.int_value };
    }
    return fail("bad_params", "probed slot result missing");
  }
  const ts = parseFact(params.timestamp);
  if (ts === null) {
    return fail("bad_params", "slot numeric fact missing");
  }
  const a = ts.kind === "int" ? intToFloat(ts.value) : ts.value;
  if (a === null) {
    return raiseError(
      "OverflowError",
      "int too large to convert to float",
    );
  }
  const verdict = intFromFloat(floatFloorDiv(a, INTERVAL_SECONDS));
  return verdict.action === "value"
    ? { action: "slot", value: verdict.value }
    : verdict;
}

function jobKeyOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "format_error")) return raiseSource("format");
  if (typeof params.probed_text === "string") {
    return { job_key: `${JOB_NAME}:${params.probed_text}` };
  }
  const slot = asObj(params.slot);
  if (slot.kind === "bool" && typeof slot.value === "boolean") {
    return { job_key: `${JOB_NAME}:${slot.value ? "True" : "False"}` };
  }
  const fact = parseFact(params.slot);
  if (fact === null || fact.kind !== "int") {
    return fail("bad_params", "job key slot fact missing");
  }
  return { job_key: `${JOB_NAME}:${fact.value.toString()}` };
}

function slotProduct(slot: bigint): Record<string, unknown> {
  const product = intToFloat(slot);
  if (product === null) {
    return raiseError(
      "OverflowError",
      "int too large to convert to float",
    );
  }
  return { product: product * INTERVAL_SECONDS };
}

function nextSlotStartOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (typeof params.slot !== "string") {
    return fail("bad_params", "slot missing");
  }
  let next: bigint;
  try {
    next = BigInt(params.slot) + 1n;
  } catch {
    return fail("bad_params", "slot not an integer");
  }
  const product = slotProduct(next);
  if (product.action === "raise_error") return product;
  return { action: "start", slot: next.toString(), ...product };
}

function nextSlotStepOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  for (const source of [
    "fromtimestamp",
    "replace",
    "tzinfo",
    "naive",
    "cmp",
    "bool",
  ]) {
    if (hasError(params, `${source}_error`)) {
      return raiseSource(source);
    }
  }
  if (typeof params.slot !== "string") {
    return fail("bad_params", "slot missing");
  }
  if (params.run_at_le_now !== true) {
    return { action: "done", slot: params.slot };
  }
  let next: bigint;
  try {
    next = BigInt(params.slot) + 1n;
  } catch {
    return fail("bad_params", "slot not an integer");
  }
  const product = slotProduct(next);
  if (product.action === "raise_error") return product;
  return { action: "increment", slot: next.toString(), ...product };
}

function planOp(): Record<string, unknown> {
  return {
    job: JOB_NAME,
    priority: "low",
    error_event: AUDIT_EVENT,
    error_status: "error",
  };
}

function summaryOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  for (const source of [
    "tier_get",
    "anomalies_get",
    "anomalies_bool",
    "anomalies_len",
    "actions_get",
    "actions_bool",
    "isoformat",
  ]) {
    if (hasError(params, `${source}_error`)) {
      return raiseSource(source);
    }
  }
  let anomalies = 0;
  if (params.anomalies_truthy === true) {
    if (typeof params.anomalies_len !== "number") {
      return fail("bad_params", "anomalies_len missing");
    }
    anomalies = params.anomalies_len;
  }
  return {
    action: "summary",
    anomalies,
    actions_source: params.actions_truthy === true ? "given" : "empty",
    audit_event: AUDIT_EVENT,
    audit_status: "success",
  };
}

function seedResultOp(
  params: Record<string, unknown>,
): Record<string, unknown> {
  if (hasError(params, "subscript_error")) {
    return raiseSource("subscript");
  }
  if (params.mode === "probed") {
    if (hasError(params, "int_error")) return raiseSource("int");
    if (typeof params.int_value === "string") {
      return { action: "value", value: params.int_value };
    }
    return fail("bad_params", "probed seed result missing");
  }
  const fact = parseFact(params.job_id);
  if (fact === null) {
    return fail("bad_params", "seed job_id fact missing");
  }
  if (fact.kind === "int") {
    return { action: "value", value: fact.value.toString() };
  }
  return intFromFloat(fact.value);
}

export interface CostAnomalyJobRequest {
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

export function dispatchCostAnomalyJob(
  request: CostAnomalyJobRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.cost_anomaly_job_space_id);
  switch (request.method) {
    case "aware_branch":
      return awareBranchOp(params);
    case "naive_branch":
      return naiveBranchOp(params);
    case "slot":
      return slotOp(params);
    case "job_key":
      return jobKeyOp(params);
    case "next_slot_start":
      return nextSlotStartOp(params);
    case "next_slot_step":
      return nextSlotStepOp(params);
    case "plan":
      return planOp();
    case "summary":
      return summaryOp(params);
    case "seed_result":
      return seedResultOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown cost anomaly job method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CostAnomalyJobRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCostAnomalyJob(request),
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
