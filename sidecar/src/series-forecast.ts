// Series forecast judgement core: validate a numeric time series
// and a forecast step count, fit the least-squares line
// y = slope*x + intercept over x = 0..n-1, project the fitted
// line over the future steps (clamped at zero: cost/usage
// quantities are non-negative), classify the trend from the
// slope relative to the mean (per-step slope beyond 1% of the
// mean is increasing/decreasing, otherwise stable) and grade
// confidence from the coefficient of determination scaled by
// sample size. Empty series projects zeros and a single sample
// projects itself, both with zero confidence and a stable
// trend -- nothing is fabricated from noise. Deterministic
// judgement only: this core reads no files and stores nothing
// -- Python keeps the series sources (cost ledger, usage
// summary, opportunity radar, CLI) as single truth and applies
// the verdict. Only numeric samples and the step count cross
// IPC; no user content and no credential crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/common/forecast.py):
// - The validation rules, thresholds and exact Chinese error
//   texts are JARVIS's own judgement, moved here verbatim so
//   series forecast judgement has ONE authority; the Python
//   copy (numpy least squares) is deleted. The one-variable
//   least-squares fit is the closed form of the same normal
//   equations, so slope/intercept agree with the deleted
//   numpy fit to float rounding (differential parity vs the
//   deleted Python, verdicts exact, floats within 1e-9 of
//   sample scale). At the exact trend boundary (slope
//   exactly 1% of the mean) the deleted numpy SVD fit
//   rounded either way case by case; this core follows the
//   stated rule exactly (beyond 1% flips, at 1% stable),
//   a registered deviation from that rounding artifact.
// - Python value semantics are kept for JSON-crossing values:
//   fact extraction in Python sends typed facts (number /
//   bool / str / none / list / dict / other type name /
//   non-finite repr / overflow / big-int text) so the exact
//   Python type names and reprs in refusal texts survive the
//   IPC boundary without sending sample string content.
//   Confidence rounding keeps Python round-half-even at 4
//   decimals.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Forecast
//   callers are global reports with no Space of their own, so
//   calls travel under the global_legacy bucket, which grants
//   nothing. Sidecar unavailable fails closed in Python: the
//   forecast raises -- no projection is fabricated locally and
//   no Python fallback decision path runs when the core is
//   down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class ForecastCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ForecastCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ForecastCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

// Python round(value, 4): round-half-even on the binary value.
function pyRound4(value: number): number {
  const scaled = value * 10000;
  const floor = Math.floor(scaled);
  const frac = scaled - floor;
  let units: number;
  if (frac > 0.5 + 1e-9) {
    units = floor + 1;
  } else if (frac < 0.5 - 1e-9) {
    units = floor;
  } else {
    units = floor % 2 === 0 ? floor : floor + 1;
  }
  return units / 10000;
}

function judgeSteps(fact: Obj): number {
  const kind = fact.t;
  if (kind === "int" && typeof fact.v === "number") {
    if (Number.isInteger(fact.v) && fact.v >= 1) return fact.v;
    return fail("forecast_invalid", `预测步数须正整数：${String(fact.v)}`);
  }
  if (kind === "bigint" && typeof fact.text === "string") {
    let parsed: bigint;
    try {
      parsed = BigInt(fact.text);
    } catch {
      return fail("forecast_invalid", `预测步数须正整数：${fact.text}`);
    }
    if (parsed < 1n) {
      return fail("forecast_invalid", `预测步数须正整数：${fact.text}`);
    }
    if (parsed > 2147483647n) {
      // The deleted Python would attempt the allocation; the
      // typed surface refuses an unallocatable projection
      // instead of hanging the sidecar (registered deviation,
      // callers ask for at most 30 steps).
      return fail("forecast_invalid", `预测步数须正整数：${fact.text}`);
    }
    return Number(parsed);
  }
  const repr = typeof fact.repr === "string" ? fact.repr : String(kind);
  return fail("forecast_invalid", `预测步数须正整数：${repr}`);
}

const SEQUENCE_TYPE_NAMES: Record<string, string> = {
  none: "NoneType",
  str: "str",
  bytes: "bytes",
  dict: "dict",
};

function judgeSamples(params: Obj): number[] {
  const kind = params.values_kind;
  if (kind !== "sequence") {
    const typeName =
      typeof kind === "string" && SEQUENCE_TYPE_NAMES[kind]
        ? SEQUENCE_TYPE_NAMES[kind]
        : typeof params.values_type === "string"
          ? params.values_type
          : String(kind);
    return fail("forecast_invalid", `样本不是数值序列：${typeName}`);
  }
  const facts = params.values;
  if (!Array.isArray(facts)) {
    return fail("forecast_invalid", "样本不是数值序列：list");
  }
  const samples: number[] = [];
  for (const raw of facts) {
    const fact = asObj(raw);
    switch (fact.t) {
      case "number": {
        const value = fact.v;
        if (typeof value !== "number" || !Number.isFinite(value)) {
          return fail(
            "forecast_invalid",
            `样本不是有限数：${String(value)}`,
          );
        }
        samples.push(value);
        break;
      }
      case "bigint": {
        const value = Number(fact.text);
        if (!Number.isFinite(value)) {
          return fail("forecast_invalid", "样本超出 float 范围");
        }
        samples.push(value);
        break;
      }
      case "overflow":
        return fail("forecast_invalid", "样本超出 float 范围");
      case "nonfinite":
        return fail(
          "forecast_invalid",
          `样本不是有限数：${String(fact.repr)}`,
        );
      case "bool":
        return fail("forecast_invalid", "样本不是数值：bool");
      case "str":
        return fail("forecast_invalid", "样本不是数值：str");
      case "none":
        return fail("forecast_invalid", "样本不是数值：NoneType");
      case "list":
        return fail("forecast_invalid", "样本不是数值：list");
      case "dict":
        return fail("forecast_invalid", "样本不是数值：dict");
      default:
        return fail(
          "forecast_invalid",
          `样本不是数值：${typeof fact.type === "string" ? fact.type : String(fact.t)}`,
        );
    }
  }
  return samples;
}

function judgeForecast(params: Obj): Record<string, unknown> {
  const steps = judgeSteps(asObj(params.steps));
  const samples = judgeSamples(params);
  const n = samples.length;
  if (n === 0) {
    return {
      projected: new Array<number>(steps).fill(0),
      historical_avg: 0,
      trend: "stable",
      confidence: 0,
      basis_points: 0,
      slope: 0,
    };
  }
  let sum = 0;
  for (const value of samples) sum += value;
  const avg = sum / n;
  if (n === 1) {
    return {
      projected: new Array<number>(steps).fill(Math.max(samples[0], 0)),
      historical_avg: avg,
      trend: "stable",
      confidence: 0,
      basis_points: 1,
      slope: 0,
    };
  }
  // Closed-form one-variable least squares over x = 0..n-1
  // (the same normal equations the deleted numpy fit solved).
  const xMean = (n - 1) / 2;
  let sxx = 0;
  let sxy = 0;
  for (let i = 0; i < n; i += 1) {
    const dx = i - xMean;
    sxx += dx * dx;
    sxy += dx * (samples[i] - avg);
  }
  const slope = sxy / sxx;
  const intercept = avg - slope * xMean;
  let ssRes = 0;
  let ssTot = 0;
  for (let i = 0; i < n; i += 1) {
    const fitted = slope * i + intercept;
    ssRes += (samples[i] - fitted) ** 2;
    ssTot += (samples[i] - avg) ** 2;
  }
  const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 1;
  const confidence = pyRound4(
    Math.max(0, Math.min(r2, 1)) * Math.min(n / 10, 1),
  );
  const rel =
    avg !== 0 ? slope / avg : slope === 0 ? 0 : Math.sign(slope);
  const trend = rel > 0.01 ? "increasing" : rel < -0.01 ? "decreasing" : "stable";
  const projected: number[] = [];
  for (let i = 0; i < steps; i += 1) {
    projected.push(Math.max(slope * (n + i) + intercept, 0));
  }
  return {
    projected,
    historical_avg: avg,
    trend,
    confidence,
    basis_points: n,
    slope,
  };
}

export interface SeriesForecastRequest {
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

export function dispatchSeriesForecast(
  request: SeriesForecastRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.forecast_space_id);
  switch (request.method) {
    case "forecast":
      return judgeForecast(params);
    default:
      return fail(
        "unknown_method",
        `unknown series forecast method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SeriesForecastRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchSeriesForecast(request) }),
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
