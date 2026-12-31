// Usage report core: the usage-summary report assembly
// judgement (previous-window filter, daily/monthly
// bucketing and order, per-bucket/current/previous
// aggregates, compare deltas, active-days daily average,
// 30-day forecast rounding, by-bot/by-model allocation
// shares, saving-tip conditions with the top-model
// >=50% rule), as a deterministic verdict. This core
// stores nothing and reads nothing -- Python keeps usage
// rows as single truth and passes typed facts only:
// the usage-grouping event facts (identity-encoded
// task/bot/model codes with sort ranks, numeric value
// facts) plus day/month codes with sort ranks and the
// previous-window created-at rank against the since
// rank. Bot ids, model names, dates and tip text never
// cross IPC; they refill locally in Python.
//
// Composition, not duplication: cost rollup, per-bot
// grouping and token conversion judgement stay in the
// usage-grouping core, and the least-squares forecast
// stays in the series-forecast core; this core calls
// their dispatches in the exact order the deleted
// Python assembly called them, so error classes and
// error order are preserved (daily aggregates, monthly
// aggregates, current, previous, forecast, per-bot
// grouping, per-model rollups in model-name order).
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
// src/gateway/usage_summary.py get_report): the rules
// are JARVIS's own judgement, moved here verbatim so
// the verdict has ONE authority; the Python copy is
// deleted. Quirks preserved: events with an empty day
// join no daily/monthly bucket but still count in the
// current aggregate; total_tokens sums int(x or 0)
// interleaved per row after the bucket rollup; a NaN
// known-part is truthy for the daily average and the
// share denominator (Python truthiness, not JS);
// share_pct is null when the known total is zero; the
// top model is the first maximum in model-name order;
// round(x, 6) / round(x, 1) are Python half-even on
// the exact binary value. Registered tightening:
// fact extraction (str() of row fields) runs over the
// whole previous window before the since filter, so
// an excluded row with an unstringifiable field now
// fails in the adapter instead of being skipped.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing; rows arrive already scope-filtered.
//   Sidecar unavailable fails closed in Python: the
//   call raises, no report is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import {
  dispatchUsageGrouping,
  pyIntOrZeroFact,
  roundDecimal,
} from "./usage-grouping.ts";
import { dispatchSeriesForecast } from "./series-forecast.ts";

export const GLOBAL_SPACE = "global_legacy";

export class UsageReportCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "UsageReportCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new UsageReportCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isInteger(value) ? value : 0;
}

function err(error: string, message: string): Obj {
  return { error, message };
}

// Rollup money strings back to the double Python float()s.
function knownValue(text: unknown): number {
  if (text === "inf") return Infinity;
  if (text === "-inf") return -Infinity;
  if (text === "nan") return NaN;
  return Number(text);
}


// Python repr() of a str/bytes token fact, for the exact
// int() error message the deleted Python assembly raised.
function pyReprFact(raw: unknown): string {
  const fact = asObj(raw);
  const text = typeof fact.value === "string" ? fact.value : "";
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  let body = "";
  for (const ch of text) {
    const cp = ch.codePointAt(0) ?? 0;
    if (ch === "\\") body += "\\\\";
    else if (ch === quote) body += `\\${quote}`;
    else if (ch === "\n") body += "\\n";
    else if (ch === "\r") body += "\\r";
    else if (ch === "\t") body += "\\t";
    else if (cp < 0x20 || cp === 0x7f) {
      body += `\\x${cp.toString(16).padStart(2, "0")}`;
    } else body += ch;
  }
  const prefix = fact.kind === "bytes" ? "b" : "";
  return `${prefix}${quote}${body}${quote}`;
}

function tokenError(raw: unknown, error: string, message: string): Obj {
  const fact = asObj(raw);
  if (error === "ValueError" &&
      (fact.kind === "string" || fact.kind === "bytes")) {
    return err(error,
      `invalid literal for int() with base 10: ${pyReprFact(raw)}`);
  }
  if (error === "TypeError" && typeof fact.type_name === "string") {
    return err(error,
      "int() argument must be a string, a bytes-like object " +
      `or a real number, not '${fact.type_name}'`);
  }
  return err(error, message);
}

interface Agg {
  calls: number;
  total_tokens: string;
  cost: string | null;
  cost_known_part: string;
  cost_complete: boolean;
  pricing_status: string;
  unknown_models: number[];
}

type AggResult = { ok: true; agg: Agg } | { ok: false; verdict: Obj };

function aggregate(
  envelopeSpace: string,
  rows: Obj[],
): AggResult {
  const rolled = dispatchUsageGrouping({
    space_id: envelopeSpace,
    method: "rollup",
    params: { events: rows },
  });
  if (rolled.error) {
    return {
      ok: false,
      verdict: err(String(rolled.error), String(rolled.message)),
    };
  }
  let totalTokens = 0n;
  for (const row of rows) {
    const tin = pyIntOrZeroFact(row.tokens_in);
    if (!tin.ok) {
      return { ok: false, verdict: tokenError(row.tokens_in, tin.error, tin.message) };
    }
    const tout = pyIntOrZeroFact(row.tokens_out);
    if (!tout.ok) {
      return { ok: false, verdict: tokenError(row.tokens_out, tout.error, tout.message) };
    }
    totalTokens += tin.value + tout.value;
  }
  return {
    ok: true,
    agg: {
      calls: rows.length,
      total_tokens: totalTokens.toString(),
      cost: (rolled.cost as string | null) ?? null,
      cost_known_part: String(rolled.cost_known_part),
      cost_complete: rolled.cost_complete === true,
      pricing_status: String(rolled.pricing_status),
      unknown_models: (rolled.unknown_models as number[]) ?? [],
    },
  };
}

function report(envelopeSpace: string, params: Obj): Obj {
  const events = (Array.isArray(params.events) ? params.events : [])
    .map(asObj);
  const prevAll = (Array.isArray(params.prev) ? params.prev : [])
    .map(asObj);
  const sinceRank = num(params.since_rank);
  const prev = prevAll.filter((row) => num(row.created_rank) < sinceRank);

  const dailyMap = new Map<number, { rank: number; rows: Obj[] }>();
  const monthlyMap = new Map<number, { rank: number; rows: Obj[] }>();
  for (const row of events) {
    if (row.day_present !== true) continue;
    const dayCode = num(row.day_code);
    let day = dailyMap.get(dayCode);
    if (!day) {
      day = { rank: num(row.day_rank), rows: [] };
      dailyMap.set(dayCode, day);
    }
    day.rows.push(row);
    const monthCode = num(row.month_code);
    let month = monthlyMap.get(monthCode);
    if (!month) {
      month = { rank: num(row.month_rank), rows: [] };
      monthlyMap.set(monthCode, month);
    }
    month.rows.push(row);
  }

  const daily: Obj[] = [];
  for (const [code, bucket] of [...dailyMap.entries()]
    .sort((a, b) => a[1].rank - b[1].rank)) {
    const result = aggregate(envelopeSpace, bucket.rows);
    if (!result.ok) return result.verdict;
    daily.push({ day_code: code, ...result.agg });
  }
  const monthly: Obj[] = [];
  for (const [code, bucket] of [...monthlyMap.entries()]
    .sort((a, b) => a[1].rank - b[1].rank)) {
    const result = aggregate(envelopeSpace, bucket.rows);
    if (!result.ok) return result.verdict;
    monthly.push({ month_code: code, ...result.agg });
  }
  const currentResult = aggregate(envelopeSpace, events);
  if (!currentResult.ok) return currentResult.verdict;
  const current = currentResult.agg;
  const previousResult = aggregate(envelopeSpace, prev);
  if (!previousResult.ok) return previousResult.verdict;
  const previous = previousResult.agg;

  const activeDays = Math.max(1, daily.length);
  const currentKnown = knownValue(current.cost_known_part);
  // Python truthiness: NaN and infinities are truthy.
  const dailyAvg = currentKnown !== 0 ? currentKnown / activeDays : 0.0;

  let forecast: Obj;
  try {
    forecast = dispatchSeriesForecast({
      space_id: envelopeSpace,
      method: "forecast",
      params: {
        steps: { t: "int", v: 30 },
        values_kind: "sequence",
        values: daily.map((day) => {
          const value = knownValue(day.cost_known_part);
          return Number.isFinite(value)
            ? { t: "number", v: value }
            : {
                t: "nonfinite",
                repr: Number.isNaN(value)
                  ? "nan"
                  : value > 0
                    ? "inf"
                    : "-inf",
              };
        }),
      },
    });
  } catch (error) {
    const errObj = error as Error & { reason?: string };
    if (errObj.reason === "forecast_invalid") {
      return err("ForecastError", errObj.message);
    }
    throw error;
  }
  // Python 3.12 sum() over floats is Neumaier compensated
  // summation; reproduce it so huge projections round to
  // the same double the deleted Python assembly produced.
  let projectedSum = 0;
  let compensation = 0;
  for (const value of forecast.projected as number[]) {
    const next = projectedSum + value;
    if (Math.abs(projectedSum) >= Math.abs(value)) {
      compensation += (projectedSum - next) + value;
    } else {
      compensation += (value - next) + projectedSum;
    }
    projectedSum = next;
  }
  projectedSum += compensation;
  const forecast30d = roundDecimal(projectedSum, 6);

  const byBot = dispatchUsageGrouping({
    space_id: envelopeSpace,
    method: "group_bots",
    params: { events },
  });
  if (byBot.error) {
    return err(String(byBot.error), String(byBot.message));
  }

  const modelMap = new Map<number, { rank: number; rows: Obj[] }>();
  for (const row of events) {
    const code = num(row.model);
    let bucket = modelMap.get(code);
    if (!bucket) {
      bucket = { rank: num(row.model_rank), rows: [] };
      modelMap.set(code, bucket);
    }
    bucket.rows.push(row);
  }
  // Python: total_known = cur["cost_known_part"] or 0.0
  const totalKnown = currentKnown === 0 ? 0.0 : currentKnown;
  const sharePct = (known: number): string | null =>
    totalKnown !== 0
      ? roundDecimal((known / totalKnown) * 100, 1)
      : null;

  const allocationByModel: Obj[] = [];
  for (const [code, bucket] of [...modelMap.entries()]
    .sort((a, b) => a[1].rank - b[1].rank)) {
    const rolled = dispatchUsageGrouping({
      space_id: envelopeSpace,
      method: "rollup",
      params: { events: bucket.rows },
    });
    if (rolled.error) {
      return err(String(rolled.error), String(rolled.message));
    }
    allocationByModel.push({
      model: code,
      cost_known_part: String(rolled.cost_known_part),
      share_pct: sharePct(knownValue(rolled.cost_known_part)),
    });
  }
  const allocationByBot = (byBot.items as Obj[]).map((item) => ({
    bot: item.bot,
    cost_known_part: String(item.cost_known_part),
    share_pct: sharePct(knownValue(item.cost_known_part)),
  }));

  let top: Obj | null = null;
  for (const item of allocationByModel) {
    if (
      top === null ||
      knownValue(item.cost_known_part) > knownValue(top.cost_known_part)
    ) {
      top = item;
    }
  }
  const topShare = top === null || top.share_pct === null
    ? null
    : Number(top.share_pct);
  const tipTopModel = top !== null && topShare !== null &&
      topShare !== 0 && topShare >= 50
    ? (top.model as number)
    : null;

  return {
    error: null,
    message: null,
    current,
    previous,
    compare: {
      calls_delta: current.calls - previous.calls,
      tokens_delta: (
        BigInt(current.total_tokens) - BigInt(previous.total_tokens)
      ).toString(),
      cost_known_delta: roundDecimal(
        currentKnown - knownValue(previous.cost_known_part),
        6,
      ),
    },
    daily,
    monthly,
    active_days: activeDays,
    forecast_daily_avg: roundDecimal(dailyAvg, 6),
    forecast_next_30d: forecast30d,
    forecast_trend: String(forecast.trend),
    forecast_confidence: forecast.confidence,
    allocation_by_bot: allocationByBot,
    allocation_by_model: allocationByModel,
    tip_unknown: current.unknown_models.length > 0,
    tip_top_model: tipTopModel,
    tip_top_share_pct: tipTopModel === null ? null : top?.share_pct,
    tip_empty: events.length === 0,
  };
}

export interface UsageReportRequest {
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

export function dispatchUsageReport(
  request: UsageReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.usage_report_space_id);
  switch (request.method) {
    case "report":
      return report(envelopeSpace, params);
    default:
      return fail(
        "unknown_method",
        `unknown usage report method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as UsageReportRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchUsageReport(request) }),
    );
  } catch (error) {
    const errObj = error as Error & {
      reason?: string;
      params?: Record<string, unknown>;
    };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: {
          name: errObj.name,
          message: errObj.message,
          reason: errObj.reason,
        },
      }),
    );
  }
}
