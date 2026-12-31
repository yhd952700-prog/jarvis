// Cost anomaly tier judgement core: per-bot daily known-price
// cost spike verdict (anomaly / normal / insufficient_data) and
// the overall scan tier (not_configured / degraded / ready).
// Deterministic judgement only: this core reads no files and
// stores nothing -- Python keeps usage-row aggregation (per bot
// per day known-price sums, unknown-price counting), report
// construction and the ops single-ledger pause as single truth.
// Bot identities and day strings never cross IPC: Python sends
// only integer bot indices, the daily cost series as numeric
// facts and known/unknown row counts, never a name, an id, user
// content or a credential. Statistics are NOT reimplemented
// here: summary / z-score outlier judgement is delegated to the
// descriptive-stats TS core (the one statistics authority), so
// no second mean/median/z formula exists.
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
// the deleted Python judgement in src/ai/cost_anomaly.py):
// - The tier contracts are JARVIS's own judgement, moved here
//   verbatim so the scan has ONE authority; the Python copies
//   are deleted. Quirks preserved: unknown price is never 0
//   (any unknown row degrades the scan, all-unknown is
//   not_configured), a series shorter than min_days is
//   insufficient_data (never judged normal), and a spike is
//   only the LAST day being a z-score outlier strictly above
//   the median (a drop never counts).
// - Inputs outside the judged domain fail closed here instead
//   of propagating incidental Python behaviour: non-integer
//   indices / counts / min_days, non-finite series or threshold
//   numbers and duplicate bot indices are refused (that shaping
//   stays Python-side, the judgement refuses anything else).
// - Leave-one-out sensitivity (2026-12-25 residual probe): a
//   single historical spike day inside the baseline inflates
//   mean/std and masks a last-day spike (28x$1 + $100 baseline,
//   last $20 = 20x median, full-sample z=0.82 read normal).
//   When the full series does not flag, the last day is
//   re-judged with exactly one baseline day removed -- but
//   only a baseline day that is itself a z-outlier within the
//   baseline, never an arbitrary day (cherry-picking a normal
//   low day to manufacture a spike is refused by construction:
//   the removal candidate set is the baseline outlier set).
//   The verdict carries judgement_basis so a pause can say
//   which basis flagged it. Median/mean reported stay the
//   full-series facts.
// - Space guard layer + JSON dispatch are the JARVIS seam: the
//   signed envelope Space must match the params Space (enforced
//   in server.ts), and a payload claiming a Space must claim
//   the envelope Space. Calls have no single Space and travel
//   under the global_legacy bucket, which grants nothing.
//   Sidecar unavailable fails closed in Python: the scan raises
//   (probe records an error tier, scan_and_pause pauses nobody)
//   -- no verdict is fabricated locally and no Python fallback
//   decision path runs when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { dispatchDescriptiveStats } from "./descriptive-stats.ts";

export const GLOBAL_SPACE = "global_legacy";

export class CostAnomalyCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "CostAnomalyCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new CostAnomalyCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function intValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("cost_anomaly_invalid", `${name} must be an integer`);
  }
  return value;
}

function countValue(value: unknown, name: string): number {
  const parsed = intValue(value, name);
  if (parsed < 0) {
    return fail("cost_anomaly_invalid", `${name} must not be negative`);
  }
  return parsed;
}

function finiteValue(value: unknown, name: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail("cost_anomaly_invalid", `${name} must be a finite number`);
  }
  return value;
}

function facts(values: number[]): Obj[] {
  return values.map((value) => ({ t: "number", v: value }));
}

function judgeSeries(
  series: number[],
  threshold: number,
  envelopeSpace: string,
): { median: number; mean: number; spike: boolean; indices: number[] } {
  let summary: Record<string, unknown>;
  let outlierResult: Record<string, unknown>;
  try {
    summary = dispatchDescriptiveStats({
      space_id: envelopeSpace,
      method: "summary",
      params: { values_kind: "sequence", values: facts(series) },
    });
    outlierResult = dispatchDescriptiveStats({
      space_id: envelopeSpace,
      method: "outliers",
      params: {
        values_kind: "sequence",
        values: facts(series),
        threshold: { t: "number", v: threshold },
      },
    });
  } catch (error) {
    const err = error as Error & { reason?: string };
    return fail(err.reason ?? "cost_anomaly_invalid", err.message);
  }
  const median = summary.median as number;
  const indices = outlierResult.indices as number[];
  return {
    median,
    mean: summary.mean as number,
    indices,
    spike:
      series.length > 0 &&
      indices.includes(series.length - 1) &&
      series[series.length - 1] > median,
  };
}

function scan(params: Obj, envelopeSpace: string): Record<string, unknown> {
  const minDays = intValue(params.min_days, "min_days");
  if (minDays < 2) {
    // A one-day "series" has no dispersion: judgement would be
    // vacuous (std 0, never flags) yet read normal/ready.
    return fail("cost_anomaly_invalid", "min_days must be at least 2");
  }
  const threshold = finiteValue(params.threshold, "threshold");
  // Absolute floor (2026-12-26 small-item ruling): a statistical
  // spike whose last day is at/below this USD amount is normal --
  // micro-spend (cents) must never pause a bot. Absent = 0
  // (legacy callers keep pure z judgement).
  const absoluteFloor = params.absolute_floor === undefined
    ? 0 : finiteValue(params.absolute_floor, "absolute_floor");
  if (absoluteFloor < 0) {
    return fail("cost_anomaly_invalid", "absolute_floor must not be negative");
  }
  const zeroFilledDays = params.zero_filled_days === undefined
    ? 0 : countValue(params.zero_filled_days, "zero_filled_days");
  const knownRows = countValue(params.known_rows, "known_rows");
  const unknownRows = countValue(params.unknown_rows, "unknown_rows");
  if (!Array.isArray(params.bots)) {
    return fail("cost_anomaly_invalid", "bots must be a list");
  }
  const seen = new Set<number>();
  let totalSeriesDays = 0;
  const bots: Record<string, unknown>[] = [];
  const anomalies: number[] = [];
  let anyInsufficient = false;
  for (const raw of params.bots) {
    const row = asObj(raw);
    const index = countValue(row.index, "bots.index");
    if (seen.has(index)) {
      return fail("cost_anomaly_invalid", "bots.index must be unique");
    }
    seen.add(index);
    if (!Array.isArray(row.series)) {
      return fail("cost_anomaly_invalid", "bots.series must be a list");
    }
    const series = row.series.map((value) =>
      finiteValue(value, "bots.series"),
    );
    if (series.some((value) => value < 0)) {
      // Daily cost is a non-negative domain; a negative day is
      // corrupt facts, not a baseline that offsets a spike.
      return fail(
        "cost_anomaly_invalid",
        "bots.series values must not be negative",
      );
    }
    totalSeriesDays += series.length;
    if (series.length < minDays) {
      anyInsufficient = true;
      bots.push({ index, tier: "insufficient_data" });
      continue;
    }
    // Statistics judgement stays with the descriptive-stats
    // core; this core only tiers its verdict.
    const judged = judgeSeries(series, threshold, envelopeSpace);
    let spike = judged.spike && series[series.length - 1] > absoluteFloor;
    let basis = "full_series";
    if (!spike && series.length >= 3 &&
        series[series.length - 1] > absoluteFloor) {
      // Leave-one-out: re-judge without a single baseline day
      // that is itself an outlier within the baseline (the
      // contaminating day), never an arbitrary day.
      const baseline = series.slice(0, -1);
      const baselineJudged = judgeSeries(
        baseline, threshold, envelopeSpace);
      for (const drop of baselineJudged.indices) {
        const subset = series.filter((_, i) => i !== drop);
        if (judgeSeries(subset, threshold, envelopeSpace).spike) {
          spike = true;
          basis = "leave_one_out_baseline_outlier";
          break;
        }
      }
    }
    bots.push({
      index,
      tier: spike ? "anomaly" : "normal",
      median_daily_cost: judged.median,
      mean_daily_cost: judged.mean,
      judgement_basis: basis,
    });
    if (spike) anomalies.push(index);
  }
  if (knownRows + zeroFilledDays < totalSeriesDays) {
    // Inconsistent facts: every series day came from at least
    // one known-price row. Refuse rather than tier
    // not_configured while still listing (and pausing on)
    // anomalies judged from those very series.
    return fail(
      "cost_anomaly_invalid",
      "known_rows is less than the total series days",
    );
  }
  let tier: string;
  if (knownRows === 0) tier = "not_configured";
  else if (anomalies.length > 0) tier = "degraded";
  else if (unknownRows > 0) tier = "degraded";
  else if (anyInsufficient) tier = "degraded";
  // A truncated input window (adapter hit its row cap) must
  // never read as a clean ready scan.
  else if (params.rows_truncated === true) tier = "degraded";
  else tier = "ready";
  return { tier, bots, anomalies };
}

export interface CostAnomalyRequest {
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

export function dispatchCostAnomaly(
  request: CostAnomalyRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.cost_anomaly_space_id);
  switch (request.method) {
    case "scan":
      return scan(params, envelopeSpace);
    default:
      return fail(
        "unknown_method",
        `unknown cost anomaly method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CostAnomalyRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCostAnomaly(request),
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
