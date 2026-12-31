// Descriptive statistics judgement core: validate a numeric
// sample set (and, for outlier detection, a z-score threshold),
// then judge the summary (count/mean/median/sample-std/min/max/
// sum), the (mean, sample-std) pair, or the indices whose |z|
// exceeds the threshold. Empty sets keep the zero contract, a
// single sample has zero std, and fewer than two samples (or a
// zero std) yields no outliers -- nothing is fabricated from
// noise. Samples are scaled by their max absolute value before
// mean/median/std/sum so huge finite values do not overflow
// mid-computation; a result that still overflows is refused,
// never returned as Infinity/NaN. Deterministic judgement
// only: this core reads no files and stores nothing -- Python
// keeps the sample sources (ada analysis, opportunity radar,
// human evaluation aggregation) as single truth and applies the
// verdict. Only numeric samples and the threshold cross IPC;
// no user content and no credential crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/common/descriptive_stats.py):
// - The validation rules, thresholds and exact Chinese error
//   texts are JARVIS's own judgement, moved here verbatim so
//   descriptive statistics judgement has ONE authority; the
//   Python copy (numpy mean/median/std) is deleted. Sums use
//   pairwise summation, the same order numpy uses, so results
//   agree with the deleted numpy computation to float rounding
//   (differential parity vs the deleted Python, verdicts and
//   outlier indices exact, floats within sample-scale epsilon).
// - Python value semantics are kept for JSON-crossing values:
//   fact extraction in Python sends typed facts (number /
//   bool / str / none / list / dict / other type name /
//   non-finite repr / overflow / big-int text) so the exact
//   Python type names and reprs in refusal texts survive the
//   IPC boundary without sending sample string content. The
//   threshold is judged before the samples, as before, so a
//   bad threshold is never masked by an empty sample set.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Statistics
//   callers are global reports with no Space of their own, so
//   calls travel under the global_legacy bucket, which grants
//   nothing. Sidecar unavailable fails closed in Python: the
//   statistics call raises -- no summary is fabricated locally
//   and no Python fallback decision path runs when the core is
//   down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class DescriptiveStatsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "DescriptiveStatsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new DescriptiveStatsCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const SEQUENCE_TYPE_NAMES: Record<string, string> = {
  none: "NoneType",
  str: "str",
  bytes: "bytes",
  dict: "dict",
};

// One typed numeric fact -> finite number, with the deleted
// Python refusal texts for the given label.
function judgeNumber(fact: Obj, label: string): number {
  switch (fact.t) {
    case "number": {
      const value = fact.v;
      if (typeof value !== "number" || !Number.isFinite(value)) {
        return fail("stats_invalid", `${label}不是有限数：${String(value)}`);
      }
      return value;
    }
    case "bigint": {
      const value = Number(fact.text);
      if (!Number.isFinite(value)) {
        return fail("stats_invalid", `${label}超出 float 范围`);
      }
      return value;
    }
    case "overflow":
      return fail("stats_invalid", `${label}超出 float 范围`);
    case "nonfinite":
      return fail("stats_invalid", `${label}不是有限数：${String(fact.repr)}`);
    case "bool":
      return fail("stats_invalid", `${label}不是数值：bool`);
    case "str":
      return fail("stats_invalid", `${label}不是数值：str`);
    case "none":
      return fail("stats_invalid", `${label}不是数值：NoneType`);
    case "list":
      return fail("stats_invalid", `${label}不是数值：list`);
    case "dict":
      return fail("stats_invalid", `${label}不是数值：dict`);
    default:
      return fail(
        "stats_invalid",
        `${label}不是数值：${typeof fact.type === "string" ? fact.type : String(fact.t)}`,
      );
  }
}

function judgeSamples(params: Obj): number[] {
  const kind = params.values_kind;
  if (kind !== "sequence") {
    const typeName =
      typeof kind === "string" && SEQUENCE_TYPE_NAMES[kind]
        ? SEQUENCE_TYPE_NAMES[kind]
        : typeof params.values_type === "string"
          ? params.values_type
          : String(kind);
    return fail("stats_invalid", `样本不是数值序列：${typeName}`);
  }
  const facts = params.values;
  if (!Array.isArray(facts)) {
    return fail("stats_invalid", "样本不是数值序列：list");
  }
  return facts.map((raw) => judgeNumber(asObj(raw), "样本"));
}

// Pairwise summation in numpy's block order (blocks of 128,
// eight partial sums), so float results track the deleted
// numpy computation instead of drifting with a naive loop.
function pairwiseSum(values: number[]): number {
  const n = values.length;
  if (n === 0) return 0;
  if (n < 8) {
    let total = 0;
    for (const value of values) total += value;
    return total;
  }
  if (n <= 128) {
    const partials = [
      values[0], values[1], values[2], values[3],
      values[4], values[5], values[6], values[7],
    ];
    let i = 8;
    for (; i + 8 <= n; i += 8) {
      for (let k = 0; k < 8; k += 1) partials[k] += values[i + k];
    }
    let total =
      ((partials[0] + partials[1]) + (partials[2] + partials[3])) +
      ((partials[4] + partials[5]) + (partials[6] + partials[7]));
    for (; i < n; i += 1) total += values[i];
    return total;
  }
  const half = Math.floor(n / 2);
  const split = half - (half % 8);
  return (
    pairwiseSum(values.slice(0, split)) +
    pairwiseSum(values.slice(split))
  );
}

interface Scaled {
  scaled: number[];
  scale: number;
}

function scaledSamples(samples: number[]): Scaled {
  let scale = 0;
  for (const value of samples) {
    const abs = Math.abs(value);
    if (abs > scale) scale = abs;
  }
  if (scale === 0) return { scaled: samples.slice(), scale: 1 };
  return { scaled: samples.map((value) => value / scale), scale };
}

function finiteResult(value: number, label: string): number {
  if (!Number.isFinite(value)) {
    return fail("stats_invalid", `${label}结果溢出：非有限`);
  }
  return value;
}

function scaledMean(scaled: number[]): number {
  return pairwiseSum(scaled) / scaled.length;
}

function scaledSampleStd(scaled: number[], mean: number): number {
  if (scaled.length < 2) return 0;
  const squares = scaled.map((value) => (value - mean) ** 2);
  return Math.sqrt(pairwiseSum(squares) / (scaled.length - 1));
}

function judgeSummary(params: Obj): Record<string, unknown> {
  const samples = judgeSamples(params);
  if (samples.length === 0) {
    return {
      count: 0, mean: 0, median: 0, std: 0, min: 0, max: 0, sum: 0,
    };
  }
  const { scaled, scale } = scaledSamples(samples);
  const mean = scaledMean(scaled);
  const sorted = scaled.slice().sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  const median =
    sorted.length % 2 === 1
      ? sorted[mid]
      : (sorted[mid - 1] + sorted[mid]) / 2;
  let min = samples[0];
  let max = samples[0];
  for (const value of samples) {
    if (value < min) min = value;
    if (value > max) max = value;
  }
  return {
    count: samples.length,
    mean: finiteResult(mean * scale, "mean"),
    median: finiteResult(median * scale, "median"),
    std: finiteResult(scaledSampleStd(scaled, mean) * scale, "std"),
    min: finiteResult(min, "min"),
    max: finiteResult(max, "max"),
    sum: finiteResult(pairwiseSum(scaled) * scale, "sum"),
  };
}

function judgeMeanStd(params: Obj): Record<string, unknown> {
  const samples = judgeSamples(params);
  if (samples.length === 0) return { mean: 0, std: 0 };
  const { scaled, scale } = scaledSamples(samples);
  const mean = scaledMean(scaled);
  return {
    mean: finiteResult(mean * scale, "mean"),
    std: finiteResult(scaledSampleStd(scaled, mean) * scale, "std"),
  };
}

function judgeOutliers(params: Obj): Record<string, unknown> {
  const thresholdFact = asObj(params.threshold);
  const limit = judgeNumber(thresholdFact, "阈值");
  if (limit < 0) {
    const repr =
      typeof thresholdFact.repr === "string"
        ? thresholdFact.repr
        : String(limit);
    return fail("stats_invalid", `阈值不能为负：${repr}`);
  }
  const samples = judgeSamples(params);
  if (samples.length < 2) return { indices: [] };
  const { scaled } = scaledSamples(samples);
  const mean = scaledMean(scaled);
  const std = scaledSampleStd(scaled, mean);
  if (std === 0) return { indices: [] };
  const indices: number[] = [];
  for (let i = 0; i < scaled.length; i += 1) {
    if (Math.abs((scaled[i] - mean) / std) > limit) indices.push(i);
  }
  return { indices };
}

export interface DescriptiveStatsRequest {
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

export function dispatchDescriptiveStats(
  request: DescriptiveStatsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.stats_space_id);
  switch (request.method) {
    case "summary":
      return judgeSummary(params);
    case "mean_std":
      return judgeMeanStd(params);
    case "outliers":
      return judgeOutliers(params);
    default:
      return fail(
        "unknown_method",
        `unknown descriptive stats method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DescriptiveStatsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDescriptiveStats(request),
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
