// Anomaly thresholds core: the metrics anomaly
// judgement (daily known-cost anomaly needs >= 7 days
// with volume, threshold max(p90, 2 x p50), days over
// threshold flagged; completed-cycle anomaly counts
// cycles over the p90; employee-load anomaly flags
// open counts at or over max(5, 2 x median open);
// insufficient samples are stated honestly, never
// judged on thin data), as a deterministic verdict.
// This core stores nothing and reads nothing -- Python
// keeps the task ledger and usage ledger rows as single
// truth and passes typed facts only: numeric daily-cost
// parts, cycle hours, open counts, and percentile
// outcome facts from the numpy percentile authority
// (percentile computation itself is not duplicated
// here). Dates and assignee ids refill locally in
// Python by flagged index; no task id, Space id, model
// name, date, user content or credential crosses IPC.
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
// src/common/metrics_registry.py _anomalies): the
// rules are JARVIS's own judgement, moved here
// verbatim so the verdict has ONE authority; the
// Python copy is deleted. Quirks preserved: a falsy
// daily cost part (None / False / 0 / -0.0 / empty)
// counts as 0.0 via the deleted ``or 0.0`` (NaN is
// truthy and stays NaN, so the percentile authority
// refuses it); the daily threshold is Python
// max(p90, 2.0 * p50) (first argument wins ties,
// -0.0 handling included) and a day is flagged only
// strictly over it; the cycle count is strictly over
// p90; the load threshold is Python
// max(5.0, 2.0 * median) and is reported unrounded,
// overload is at-or-over; threshold_known_cost is
// round(x, 6) and p90_hours round(x, 4), Python
// half-even on the exact binary value. Percentile
// outcome facts carry the authority's refusal
// (class + message); this core surfaces it exactly
// where the deleted Python would have raised -- the
// daily p90 refusal before the p50 refusal, and only
// when the sample gate passes, so thin samples stay
// honestly insufficient even with unusable parts.
// The three sections are judged in three calls in the
// old order (daily, cycle, load) so extraction and
// refusal errors interleave exactly as before. Core
// unavailable fails closed in Python: the call raises
// -- no anomaly verdict is fabricated locally and no
// Python fallback decision path runs when the core is
// down.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { roundDecimal } from "./usage-grouping.ts";

export const GLOBAL_SPACE = "global_legacy";
export const MIN_ANOMALY_DAYS = 7;

export class AnomalyThresholdsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AnomalyThresholdsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new AnomalyThresholdsCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function err(error: string, message: string): Obj {
  return { error, message };
}

// A captured Python numeric fact. ``other`` carries no
// content; its comparison value is NaN, which is
// unreachable in a verdict because the percentile
// authority refuses such samples first.
function factValue(raw: unknown): number {
  const fact = asObj(raw);
  switch (fact.t) {
    case "none":
      return NaN;
    case "bool":
      return fact.v === true ? 1 : 0;
    case "int":
    case "float":
      return typeof fact.v === "number" ? fact.v : NaN;
    case "bigint":
      // Exact comparison goes through gtFact/geFact;
      // this fallback is never the verdict path.
      return NaN;
    case "nonfinite":
      return fact.repr === "inf"
        ? Infinity
        : fact.repr === "-inf"
          ? -Infinity
          : NaN;
    default:
      return NaN;
  }
}


// Exact Python int-vs-float comparison for bigint
// facts: a double past 2^52 is integer-valued and
// BigInt(double) is exact; below that, an integer
// beats a non-integer double iff it beats its floor.
function bigintCompare(raw: unknown, threshold: number): number {
  const fact = asObj(raw);
  const bi = BigInt(typeof fact.text === "string" ? fact.text : "0");
  if (Number.isNaN(threshold)) return NaN;
  if (threshold === Infinity) return -1;
  if (threshold === -Infinity) return 1;
  if (Number.isInteger(threshold)) {
    const bt = BigInt(threshold);
    return bi > bt ? 1 : bi < bt ? -1 : 0;
  }
  const bf = BigInt(Math.floor(threshold));
  return bi > bf ? 1 : -1;
}

function gtFact(raw: unknown, threshold: number): boolean {
  if (asObj(raw).t === "bigint") return bigintCompare(raw, threshold) > 0;
  return factValue(raw) > threshold;
}

function geFact(raw: unknown, threshold: number): boolean {
  if (asObj(raw).t === "bigint") return bigintCompare(raw, threshold) >= 0;
  return factValue(raw) >= threshold;
}

// The deleted Python ``part or 0.0``: None and falsy
// numerics count as 0.0; NaN is truthy and stays NaN.
function orZeroValue(raw: unknown): number {
  const fact = asObj(raw);
  if (fact.t === "none") return 0.0;
  const value = factValue(raw);
  return value === 0 ? 0.0 : value;
}

type PercentileOutcome =
  | { ok: true; value: number }
  | { ok: false; error: string; message: string };

function percentileOutcome(raw: unknown): PercentileOutcome {
  const fact = asObj(raw);
  if (fact.t === "error") {
    return {
      ok: false,
      error: typeof fact.class === "string" ? fact.class : "ValueError",
      message: typeof fact.message === "string" ? fact.message : "",
    };
  }
  return { ok: true, value: typeof fact.v === "number" ? fact.v : NaN };
}

// Python max(a, b): b wins only when strictly greater.
function pyMax(a: number, b: number): number {
  return b > a ? b : a;
}

function judgeDaily(params: Obj): Obj {
  const parts = Array.isArray(params.parts) ? params.parts : [];
  if (parts.length < MIN_ANOMALY_DAYS) {
    return {
      error: null,
      status: "insufficient_sample",
      sample_days: parts.length,
      required_days: MIN_ANOMALY_DAYS,
      threshold_known_cost: null,
      flagged_indices: [],
    };
  }
  const p90 = percentileOutcome(params.p90);
  if (!p90.ok) return err(p90.error, p90.message);
  const p50 = percentileOutcome(params.p50);
  if (!p50.ok) return err(p50.error, p50.message);
  const threshold = pyMax(p90.value, 2.0 * p50.value);
  const flagged: number[] = [];
  parts.forEach((raw, index) => {
    if (asObj(raw).t === "bigint" ? gtFact(raw, threshold) : orZeroValue(raw) > threshold) flagged.push(index);
  });
  return {
    error: null,
    status: "ok",
    sample_days: parts.length,
    required_days: null,
    threshold_known_cost: roundDecimal(threshold, 6),
    flagged_indices: flagged,
  };
}

function judgeCycle(params: Obj): Obj {
  const cycles = Array.isArray(params.cycles) ? params.cycles : [];
  if (cycles.length === 0) {
    return {
      error: null,
      status: "insufficient_sample",
      sample: 0,
      p90_hours: null,
      over_p90_count: 0,
    };
  }
  const p90 = percentileOutcome(params.p90);
  if (!p90.ok) return err(p90.error, p90.message);
  let over = 0;
  for (const raw of cycles) {
    if (factValue(raw) > p90.value) over += 1;
  }
  return {
    error: null,
    status: "ok",
    sample: cycles.length,
    p90_hours: roundDecimal(p90.value, 4),
    over_p90_count: over,
  };
}

function judgeLoad(params: Obj): Obj {
  const opens = Array.isArray(params.opens) ? params.opens : [];
  if (opens.length === 0) {
    return {
      error: null,
      threshold_open: null,
      overloaded_indices: [],
    };
  }
  const p50 = percentileOutcome(params.p50);
  if (!p50.ok) return err(p50.error, p50.message);
  const threshold = pyMax(5.0, 2.0 * p50.value);
  const overloaded: number[] = [];
  opens.forEach((raw, index) => {
    if (geFact(raw, threshold)) overloaded.push(index);
  });
  return {
    error: null,
    // Unrounded, as the deleted Python reported it;
    // String() round-trips the exact double (and
    // Infinity) through Python float().
    threshold_open: String(threshold),
    overloaded_indices: overloaded,
  };
}

export interface AnomalyThresholdsRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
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

export function dispatchAnomalyThresholds(
  request: AnomalyThresholdsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.anomaly_thresholds_space_id);
  switch (request.method) {
    case "daily":
      return judgeDaily(params);
    case "cycle":
      return judgeCycle(params);
    case "load":
      return judgeLoad(params);
    default:
      return fail(
        "unknown_method",
        `unknown anomaly thresholds method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AnomalyThresholdsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchAnomalyThresholds(request),
      }),
    );
  } catch (error) {
    const errObj = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: errObj.name, message: errObj.message, reason: errObj.reason },
      }),
    );
    process.exitCode = 1;
  }
}
