// Forecast presentation core: the metrics forecast
// presentation judgement (insufficient-sample honesty,
// forecaster-unavailable honesty, residual-sigma
// prediction interval at +-1.96 sigma with the low
// bound clamped at zero, Python half-even rounding),
// as a deterministic verdict. This core stores nothing
// and reads nothing -- Python keeps the series sources
// (usage ledger daily costs, completed-task counts) as
// single truth and passes typed facts only: numeric
// series facts (float conversion results or captured
// conversion errors) and, for an injected forecaster,
// result facts. The label text never crosses IPC; it
// refills locally in Python.
//
// Composition, not duplication: the least-squares
// forecast stays in the series-forecast core; the
// "present" op calls its dispatch and maps its refusal
// to the unavailable verdict exactly as the deleted
// Python caught the ForecastError. An injected
// forecaster still runs in Python (gate op first, so
// the insufficient-sample verdict precedes the call as
// before); its result facts are judged here.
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
// src/common/metrics_registry.py forecast_presentation):
// the rules are JARVIS's own judgement, moved here
// verbatim so the verdict has ONE authority; the
// Python copy is deleted. Quirks preserved: fewer
// than 4 samples is insufficient_sample with no
// projection; a forecaster exception is unavailable
// naming only the exception type; the interval half
// width grows with step distance from the sample
// centre; low is max(0.0, projected - half) with
// Python max semantics (NaN projected yields low 0.0
// after rounding, high NaN); round(x, 6) / round(x, 4)
// are Python half-even on the exact binary value;
// residual variance uses Python 3.12 Neumaier
// compensated sum(). Registered tightening: fact
// extraction materializes an injected forecaster's
// projected sequence and captures each result
// attribute once, so a generator projected sequence
// now yields its elements in both interval and
// projected (the deleted Python exhausted it in the
// interval loop and reported projected=[]), and
// attribute side effects fire once in capture order.
// Core unavailable fails closed in Python: the call
// raises -- no presentation is fabricated locally and
// no Python fallback decision path runs when the
// core is down (the deleted Python caught a down
// forecast core as unavailable; the presentation
// core itself being down now raises, registered).
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { dispatchSeriesForecast } from "./series-forecast.ts";
import { roundDecimal } from "./usage-grouping.ts";

export const GLOBAL_SPACE = "global_legacy";
export const MIN_FORECAST_SAMPLE = 4;

export class ForecastPresentationCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ForecastPresentationCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ForecastPresentationCoreError(reason, message);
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

// A captured Python float-conversion fact: either the
// converted value (finite, or non-finite by repr) or
// the exact exception the conversion raised.
type FloatFact =
  | { ok: true; value: number }
  | { ok: false; error: string; message: string };

function floatFact(raw: unknown): FloatFact {
  const fact = asObj(raw);
  if (fact.t === "error") {
    return {
      ok: false,
      error: typeof fact.error === "string" ? fact.error : "ValueError",
      message: typeof fact.message === "string" ? fact.message : "",
    };
  }
  if (fact.t === "nonfinite") {
    const value =
      fact.repr === "inf"
        ? Infinity
        : fact.repr === "-inf"
          ? -Infinity
          : NaN;
    return { ok: true, value };
  }
  if (fact.t === "none") {
    // _round(None) is None; callers that need a float
    // check this marker via value NaN sentinel is wrong,
    // so none is only produced where handled upstream.
    return { ok: true, value: NaN };
  }
  const value = typeof fact.v === "number" ? fact.v : NaN;
  return { ok: true, value };
}

// Series facts: float conversion of every element ran
// in the adapter in old order, stopping at the first
// conversion/iteration error; that error precedes the
// insufficient-sample verdict, as before.
function judgeSeries(params: Obj): number[] | Obj {
  const facts = params.values;
  if (!Array.isArray(facts)) {
    return err("TypeError", "values facts missing");
  }
  const series: number[] = [];
  for (const raw of facts) {
    const fact = floatFact(raw);
    if (!fact.ok) return err(fact.error, fact.message);
    series.push(fact.value);
  }
  return series;
}

function insufficient(sample: number): Obj {
  return {
    error: null,
    status: "insufficient_sample",
    sample,
    required_sample: MIN_FORECAST_SAMPLE,
    projected: null,
    interval: null,
    note: `样本 ${sample} 个，少于 ${MIN_FORECAST_SAMPLE} 个，不给假预测`,
  };
}

function unavailable(sample: number, errorType: string): Obj {
  return {
    error: null,
    status: "unavailable",
    sample,
    projected: null,
    interval: null,
    note: `预测核心不可用：${errorType}`,
  };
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

interface ResultFacts {
  slope: FloatFact;
  historicalAvg: FloatFact;
  trendError: { error: string; message: string } | null;
  trend: unknown;
  confidence: FloatFact | { ok: true; value: null };
  projectedError: { error: string; message: string } | null;
  projected: Obj[];
}

function judgeInterval(
  series: number[],
  result: ResultFacts,
): Obj {
  const n = series.length;
  if (!result.slope.ok) return err(result.slope.error, result.slope.message);
  const slope = result.slope.value;
  if (!result.historicalAvg.ok) {
    return err(result.historicalAvg.error, result.historicalAvg.message);
  }
  const historicalAvg = result.historicalAvg.value;
  const intercept = historicalAvg - (slope * (n - 1)) / 2.0;
  const residuals = series.map((v, i) => v - (intercept + slope * i));
  const variance =
    n > 2 ? pySum(residuals.map((r) => r * r)) / (n - 2) : 0.0;
  // Python max(variance, 0.0): NaN variance stays NaN.
  const sigma = Math.sqrt(variance >= 0.0 ? variance : variance === variance ? 0.0 : variance);
  const xBar = (n - 1) / 2.0;
  const sxxRaw = pySum(series.map((_, i) => (i - xBar) ** 2));
  const sxx = sxxRaw !== 0 ? sxxRaw : 1.0;
  if (result.projectedError) {
    return err(result.projectedError.error, result.projectedError.message);
  }
  const interval: Obj[] = [];
  const projectedOut: Array<string | null> = [];
  for (let index = 0; index < result.projected.length; index += 1) {
    const h = index + 1;
    const element = asObj(result.projected[index]);
    const x = n - 1 + h;
    const half =
      1.96 * sigma * Math.sqrt(1.0 + 1.0 / n + (x - xBar) ** 2 / sxx);
    // Dict order in the deleted Python: projected
    // rounding first, then low (projected - half),
    // then high (projected + half).
    const roundFact = asObj(element.round);
    let rounded: string | null;
    if (roundFact.t === "none") {
      rounded = null;
    } else {
      const fact = floatFact(roundFact);
      if (!fact.ok) return err(fact.error, fact.message);
      rounded = roundDecimal(fact.value, 6);
    }
    const arith = asObj(element.arith);
    if (arith.t === "error") {
      return err(
        typeof arith.error === "string" ? arith.error : "TypeError",
        typeof arith.message === "string" ? arith.message : "",
      );
    }
    if (arith.t !== "number") {
      const typeName =
        typeof arith.type_name === "string" ? arith.type_name : "object";
      return err(
        "TypeError",
        `unsupported operand type(s) for -: '${typeName}' and 'float'`,
      );
    }
    const projectedValue =
      typeof arith.v === "number"
        ? arith.v
        : arith.repr === "inf"
          ? Infinity
          : arith.repr === "-inf"
            ? -Infinity
            : NaN;
    // Python max(0.0, projected - half): NaN loses to 0.0.
    const lowRaw = projectedValue - half;
    const low = lowRaw > 0.0 ? lowRaw : 0.0;
    const high = projectedValue + half;
    interval.push({
      step: h,
      projected: rounded,
      low: roundDecimal(low, 6),
      high: roundDecimal(high, 6),
    });
    projectedOut.push(rounded);
  }
  if (result.trendError) {
    return err(result.trendError.error, result.trendError.message);
  }
  let confidence: string | null;
  if (result.confidence.ok && result.confidence.value === null) {
    confidence = null;
  } else if (!result.confidence.ok) {
    return err(result.confidence.error, result.confidence.message);
  } else {
    confidence = roundDecimal(result.confidence.value as number, 4);
  }
  return {
    error: null,
    status: "ok",
    sample: n,
    trend: result.trend ?? null,
    confidence,
    historical_avg: roundDecimal(historicalAvg, 6),
    projected: projectedOut,
    interval,
    basis:
      `${n} 个时间点最小二乘趋势投影（forecast 单出口）；` +
      "区间=投影±1.96×残差σ 预测区间，下限钳 0",
  };
}

function presentDefault(params: Obj, envelopeSpace: string): Obj {
  const series = judgeSeries(params);
  if (!Array.isArray(series)) return series;
  if (series.length < MIN_FORECAST_SAMPLE) {
    return insufficient(series.length);
  }
  const values = series.map((value) =>
    Number.isFinite(value)
      ? { t: "number", v: value }
      : {
          t: "nonfinite",
          repr: Number.isNaN(value) ? "nan" : value > 0 ? "inf" : "-inf",
        },
  );
  let forecast: Obj;
  try {
    forecast = dispatchSeriesForecast({
      space_id: envelopeSpace,
      method: "forecast",
      params: { steps: params.steps, values_kind: "sequence", values },
    });
  } catch (error) {
    const errObj = error as Error & { reason?: string };
    if (errObj.reason === "forecast_invalid") {
      return unavailable(series.length, "ForecastError");
    }
    throw error;
  }
  const projected = (forecast.projected as number[]).map((value) => ({
    round: { t: "float", v: value },
    arith: { t: "number", v: value },
  }));
  return judgeInterval(series, {
    slope: { ok: true, value: forecast.slope as number },
    historicalAvg: { ok: true, value: forecast.historical_avg as number },
    trendError: null,
    trend: forecast.trend,
    confidence: { ok: true, value: forecast.confidence as number },
    projectedError: null,
    projected,
  });
}

function gate(params: Obj): Obj {
  const series = judgeSeries(params);
  if (!Array.isArray(series)) return series;
  if (series.length < MIN_FORECAST_SAMPLE) {
    return { ...insufficient(series.length), proceed: false };
  }
  return { error: null, proceed: true, sample: series.length };
}

function presentResult(params: Obj): Obj {
  const series = judgeSeries(params);
  if (!Array.isArray(series)) return series;
  const result = asObj(params.result);
  const trendFact = asObj(result.trend);
  const confidenceFact = asObj(result.confidence);
  const projectedFact = asObj(result.projected);
  return judgeInterval(series, {
    slope: floatFact(result.slope),
    historicalAvg: floatFact(result.historical_avg),
    trendError:
      trendFact.t === "error"
        ? {
            error: typeof trendFact.error === "string" ? trendFact.error : "AttributeError",
            message: typeof trendFact.message === "string" ? trendFact.message : "",
          }
        : null,
    trend: null,
    confidence:
      confidenceFact.t === "none"
        ? { ok: true, value: null }
        : floatFact(confidenceFact),
    projectedError:
      projectedFact.t === "error"
        ? {
            error: typeof projectedFact.error === "string" ? projectedFact.error : "TypeError",
            message: typeof projectedFact.message === "string" ? projectedFact.message : "",
          }
        : null,
    projected: Array.isArray(projectedFact.items)
      ? (projectedFact.items as Obj[])
      : [],
  });
}

function presentUnavailable(params: Obj): Obj {
  const series = judgeSeries(params);
  if (!Array.isArray(series)) return series;
  const errorType =
    typeof params.error_type === "string" ? params.error_type : "Exception";
  return unavailable(series.length, errorType);
}

export interface ForecastPresentationRequest {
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

export function dispatchForecastPresentation(
  request: ForecastPresentationRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.forecast_presentation_space_id);
  switch (request.method) {
    case "present":
      return presentDefault(params, envelopeSpace);
    case "gate":
      return gate(params);
    case "present_result":
      return presentResult(params);
    case "unavailable":
      return presentUnavailable(params);
    default:
      return fail(
        "unknown_method",
        `unknown forecast presentation method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ForecastPresentationRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchForecastPresentation(request),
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
