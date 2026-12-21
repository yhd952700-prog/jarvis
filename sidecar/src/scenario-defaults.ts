// Scenario defaults core: the metrics scenario-defaults
// judgement (unit cost from known spend per completed
// task, lead days from the cycle p50 with the p90-p50
// spread as a normal-approximation sigma, defect rate
// from terminal tasks, volatility as the coefficient of
// variation of daily known cost; every field without a
// real basis is None with the reason stated, never a
// fabricated default), as a deterministic verdict.
// This core stores nothing and reads nothing -- Python
// keeps the task ledger and usage ledger rows as single
// truth and passes typed facts only: completion/cycle/
// spend aggregate facts (counts and numeric bucket
// facts). Assumption text refills locally in Python
// from the verdict; no task id, Space id, model name,
// date, user content or credential crosses IPC.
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
// src/common/metrics_registry.py scenario_defaults):
// the rules are JARVIS's own judgement, moved here
// verbatim so the verdict has ONE authority; the
// Python copy is deleted. Quirks preserved: a falsy
// known-cost part (0.0 / -0.0 / None) counts as 0.0
// via the deleted ``or 0.0``; unit cost needs both a
// completed task and positive known spend (NaN spend
// is no basis, infinite spend derives an infinite
// unit cost); lead needs >= 3 cycle samples and a
// present p50, lead sigma clamps the spread with
// Python max(spread, 0.0) semantics (NaN spread stays
// NaN, -0.0 spread stays -0.0); defect rate needs a
// terminal (completed+failed) task, cancelled tasks
// do not count; volatility needs >= 4 days with
// volume and a positive mean (zero/negative/NaN mean
// is stated as zero-mean no-basis), variance is the
// population variance via Python 3.12 Neumaier
// compensated sum() and each squared term keeps
// Python float ``** 2`` overflow semantics (a finite
// term beyond float range is an OverflowError, not
// infinity); round(x, 6) / round(x, 4) are Python
// half-even on the exact binary value. Aggregate
// fact extraction (completion counts, cycle
// percentiles via the numpy percentile authority,
// spend buckets) stays in Python in the old order, so
// its errors precede the verdict exactly as before.
// Core unavailable fails closed in Python: the call
// raises -- no defaults are fabricated locally and no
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
export const MIN_FORECAST_SAMPLE = 4;

export class ScenarioDefaultsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ScenarioDefaultsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ScenarioDefaultsCoreError(reason, message);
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

// A captured Python float fact: finite value, non-finite
// by repr, or None.
type FloatFact =
  | { present: true; value: number }
  | { present: false };

function floatFact(raw: unknown): FloatFact {
  const fact = asObj(raw);
  if (fact.t === "none") return { present: false };
  if (fact.t === "nonfinite") {
    const value =
      fact.repr === "inf"
        ? Infinity
        : fact.repr === "-inf"
          ? -Infinity
          : NaN;
    return { present: true, value };
  }
  const value = typeof fact.v === "number" ? fact.v : NaN;
  return { present: true, value };
}

// The deleted Python ``part or 0.0``: None and +-0.0
// count as 0.0; NaN is truthy and stays NaN.
function orZero(fact: FloatFact): number {
  if (!fact.present) return 0.0;
  return fact.value === 0 ? 0.0 : fact.value;
}

function intFact(raw: unknown): number {
  return typeof raw === "number" ? raw : 0;
}

// Python 3.12 sum() over floats: Neumaier compensated.
function pySum(values: number[]): number {
  let total = 0;
  let compensation = 0;
  for (const value of values) {
    const next = total + value;
    if (Math.abs(total) >= Math.abs(value)) {
      compensation += (total - next) + value;
    } else {
      compensation += (value - next) + total;
    }
    total = next;
  }
  // CPython applies the compensation only when finite:
  // an infinite partial sum stays infinite, never NaN.
  return compensation !== 0 && Number.isFinite(compensation)
    ? total + compensation
    : total;
}

function judgeDefaults(params: Obj): Obj {
  const completed = intFact(params.completed);
  const failed = intFact(params.failed);
  const cycleSample = intFact(params.cycle_sample);
  const cycleP50 = floatFact(params.cycle_p50);
  const cycleP90 = floatFact(params.cycle_p90);
  const totalKnown = orZero(floatFact(params.total_known_part));
  const dailyParts = Array.isArray(params.daily_cost_parts)
    ? params.daily_cost_parts
    : [];
  const dailyCosts = dailyParts.map((raw) => orZero(floatFact(raw)));

  const defaults: Obj = { quantity: "1", fixed_cost: "0" };

  const unitCostBasis = completed > 0 && totalKnown > 0;
  defaults.unit_cost = unitCostBasis
    ? roundDecimal(totalKnown / completed, 6)
    : null;

  const leadBasis = cycleSample >= 3 && cycleP50.present;
  if (leadBasis) {
    const p50 = (cycleP50 as { value: number }).value;
    const p90 = cycleP90.present ? cycleP90.value : NaN;
    defaults.lead_days = roundDecimal(p50 / 24.0, 4);
    const spread = (p90 - p50) / 24.0;
    // Python max(spread, 0.0): NaN stays NaN, -0.0 stays.
    const clamped = 0.0 > spread ? 0.0 : spread;
    defaults.lead_std_days = roundDecimal(clamped / 1.2816, 4);
  } else {
    defaults.lead_days = null;
    defaults.lead_std_days = null;
  }

  const terminal = completed + failed;
  const defectBasis = terminal > 0;
  defaults.defect_rate = defectBasis
    ? roundDecimal(failed / terminal, 4)
    : null;

  let volatilityStatus: string;
  if (dailyCosts.length >= MIN_FORECAST_SAMPLE) {
    const mean = pySum(dailyCosts) / dailyCosts.length;
    if (mean > 0) {
      const squares: number[] = [];
      for (const value of dailyCosts) {
        const diff = value - mean;
        const square = diff * diff;
        // Python float ``** 2`` raises OverflowError on a
        // finite result beyond float range; multiplication
        // would silently give infinity.
        if (square === Infinity && Number.isFinite(diff)) {
          return err(
            "OverflowError",
            "(34, 'Numerical result out of range')",
          );
        }
        squares.push(square);
      }
      const variance = pySum(squares) / dailyCosts.length;
      defaults.volatility = roundDecimal(
        Math.sqrt(variance) / mean, 4);
      volatilityStatus = "derived";
    } else {
      defaults.volatility = null;
      volatilityStatus = "zero_mean";
    }
  } else {
    defaults.volatility = null;
    volatilityStatus = "insufficient_days";
  }

  return {
    error: null,
    defaults,
    unit_cost_basis: unitCostBasis,
    lead_basis: leadBasis,
    defect_basis: defectBasis,
    terminal,
    cycle_sample: cycleSample,
    daily_days: dailyCosts.length,
    volatility_status: volatilityStatus,
    note: "默认值取真实账本聚合，只供方案对比，不自动执行；" +
      "None 字段须手填，假设逐条显式如上",
  };
}

export interface ScenarioDefaultsRequest {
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

export function dispatchScenarioDefaults(
  request: ScenarioDefaultsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.scenario_defaults_space_id);
  switch (request.method) {
    case "defaults":
      return judgeDefaults(params);
    default:
      return fail(
        "unknown_method",
        `unknown scenario defaults method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ScenarioDefaultsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchScenarioDefaults(request),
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
