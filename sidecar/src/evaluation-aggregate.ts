// Evaluation aggregate core: the remaining evaluation
// metrics judgement (simplified METEOR unigram match /
// fragment penalty, CostMetrics compute total/cost/
// tokens-per-second, MetricAggregator mean / sample
// std-dev / confidence interval / summary / all-metrics),
// as a deterministic verdict. This core stores nothing
// and reads nothing -- Python keeps the aggregator state
// and passes typed facts only: token identity codes
// (reference/hypothesis text never crosses IPC),
// numeric operands as exact integers (decimal strings)
// or doubles, and percentile outcome facts from the
// numpy percentile authority (percentile computation is
// not duplicated). Metric names refill locally in
// Python by index.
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
// src/evaluation/metrics.py meteor_score /
// CostMetrics.compute / MetricAggregator mean, std_dev,
// confidence_interval, summary, all_metrics): the rules
// are JARVIS's own judgement, moved here verbatim so
// the verdict has ONE authority; the Python copy is
// deleted. BLEU/ROUGE stay with their mature authorities
// (sacrebleu / rouge-score) and percentile stays with
// the numpy authority; toxicity/bias/harmful keyword
// heuristics are not moved (sensitive-content surface).
// Quirks preserved: METEOR alpha is accepted and never
// used, empty/no-match scores are 0.0 before beta/gamma
// are touched, fragment chunks come from the greedy
// first-unmatched-reference scan; aggregator empty mean
// and summary are honest zeros, std-dev and confidence
// interval degenerate below two values without touching
// the value/confidence, the z table is exactly
// {0.90: 1.645, 0.95: 1.96, 0.99: 2.576} with 1.96
// fallback, summary evaluates mean, std-dev, min, max,
// then p25/p50/p75 percentile outcomes in that order,
// and min/max keep the first value on nan comparisons
// exactly as Python does. Python numeric semantics are
// preserved: exact integer arithmetic, int/int true
// division correctly rounded, float sum() Neumaier
// compensated summation (ints before the first float
// accumulate exactly, ints after it add plainly),
// int-to-float conversion overflow refusal, float pow
// overflow refusal. Registered tightening vs the
// deleted Python: non-numeric operands/values are
// refused with ValueError instead of incidental
// TypeErrors (same tightening family as the numeric
// evaluation metrics core). Core unavailable fails
// closed in Python: the call raises -- no score is
// fabricated locally and no Python fallback decision
// path runs when the core is down.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class EvaluationAggregateCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "EvaluationAggregateCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new EvaluationAggregateCoreError(reason, message);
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

// Numeric operand facts captured in Python extraction:
// exact integers as decimal strings, doubles (finite,
// or "inf"/"-inf"/"nan"), the refusal for non-numeric
// operands, or "other" for a hashable non-numeric
// confidence (z-table fallback, as Python dict get).
type Num =
  | { kind: "int"; value: bigint }
  | { kind: "float"; value: number }
  | { kind: "error"; error: string; message: string }
  | { kind: "other" };

type NumResult =
  | { ok: true; value: Num }
  | { ok: false; error: string; message: string };

function numFact(raw: unknown): Num {
  const fact = asObj(raw);
  if (fact.t === "error") {
    return {
      kind: "error",
      error: typeof fact.class === "string" ? fact.class : "ValueError",
      message: typeof fact.message === "string" ? fact.message : "",
    };
  }
  if (fact.t === "other") return { kind: "other" };
  if (fact.t === "int") {
    try {
      return { kind: "int", value: BigInt(String(fact.v)) };
    } catch {
      return { kind: "int", value: 0n };
    }
  }
  const v = fact.v;
  if (typeof v === "number") return { kind: "float", value: v };
  if (v === "inf") return { kind: "float", value: Infinity };
  if (v === "-inf") return { kind: "float", value: -Infinity };
  return { kind: "float", value: NaN };
}

function encodeFloat(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Infinity) return "inf";
  if (value === -Infinity) return "-inf";
  if (Object.is(value, -0)) return "-0";
  return String(value);
}

function numOut(num: Num): Obj {
  return num.kind === "int"
    ? { t: "int", v: num.value.toString() }
    : { t: "float", v: encodeFloat((num as { value: number }).value) };
}

function floatNum(value: number): Num {
  return { kind: "float", value };
}

function intNum(value: bigint): Num {
  return { kind: "int", value };
}

const OVERFLOW: NumResult = {
  ok: false,
  error: "OverflowError",
  message: "int too large to convert to float",
};

// Python int -> float conversion: correctly rounded,
// OverflowError beyond the double range.
function intToFloat(value: bigint): NumResult {
  const asNumber = Number(value);
  if (!Number.isFinite(asNumber)) return OVERFLOW;
  return { ok: true, value: floatNum(asNumber) };
}

function toFloat(num: Num): NumResult {
  if (num.kind === "float") return { ok: true, value: num };
  if (num.kind === "int") return intToFloat(num.value);
  if (num.kind === "error") {
    return { ok: false, error: num.error, message: num.message };
  }
  return {
    ok: false,
    error: "ValueError",
    message: "evaluation aggregate operand must be numeric",
  };
}

function surface(num: Num): NumResult | null {
  if (num.kind === "error") {
    return { ok: false, error: num.error, message: num.message };
  }
  if (num.kind === "other") {
    return {
      ok: false,
      error: "ValueError",
      message: "evaluation aggregate operand must be numeric",
    };
  }
  return null;
}

// Correctly rounded double for the exact rational
// numerator/denominator (Python int/int true division),
// round-half-even including subnormal quotients.
function rationalToFloat(numerator: bigint, denominator: bigint): number {
  if (numerator === 0n) return 0;
  const negative = (numerator < 0n) !== (denominator < 0n);
  const n = numerator < 0n ? -numerator : numerator;
  const d = denominator < 0n ? -denominator : denominator;
  const bitLen = (x: bigint) => x.toString(2).length;
  let exponent = bitLen(n) - bitLen(d);
  const scaledCompare = exponent >= 0
    ? (n >= (d << BigInt(exponent)) ? 1 : -1)
    : ((n << BigInt(-exponent)) >= d ? 1 : -1);
  if (scaledCompare < 0) exponent -= 1;
  // value in [2^exponent, 2^(exponent+1))
  if (exponent > 1023) return negative ? -Infinity : Infinity;
  const shift = exponent >= -1022 ? 52 - exponent : 1074;
  let scaledNum = n;
  let scaledDen = d;
  if (shift >= 0) scaledNum = n << BigInt(shift);
  else scaledDen = d << BigInt(-shift);
  let quotient = scaledNum / scaledDen;
  const remainder = scaledNum % scaledDen;
  const twice = remainder * 2n;
  if (twice > scaledDen
      || (twice === scaledDen && (quotient & 1n) === 1n)) {
    quotient += 1n;
  }
  let value: number;
  if (exponent >= -1022) {
    if (quotient >= 2n ** 53n) {
      quotient = quotient >> 1n;
      exponent += 1;
      if (exponent > 1023) return negative ? -Infinity : Infinity;
    }
    value = Number(quotient) * 2 ** (exponent - 52);
  } else {
    value = Number(quotient) * 2 ** -1074;
  }
  return negative ? -value : value;
}

function add(a: Num, b: Num): NumResult {
  const bad = surface(a) ?? surface(b);
  if (bad) return bad;
  if (a.kind === "int" && b.kind === "int") {
    return { ok: true, value: intNum(a.value + b.value) };
  }
  const fa = toFloat(a);
  if (!fa.ok) return fa;
  const fb = toFloat(b);
  if (!fb.ok) return fb;
  return {
    ok: true,
    value: floatNum(
      (fa.value as { value: number }).value +
        (fb.value as { value: number }).value),
  };
}

function sub(a: Num, b: Num): NumResult {
  const bad = surface(a) ?? surface(b);
  if (bad) return bad;
  if (a.kind === "int" && b.kind === "int") {
    return { ok: true, value: intNum(a.value - b.value) };
  }
  const fa = toFloat(a);
  if (!fa.ok) return fa;
  const fb = toFloat(b);
  if (!fb.ok) return fb;
  return {
    ok: true,
    value: floatNum(
      (fa.value as { value: number }).value -
        (fb.value as { value: number }).value),
  };
}

function mul(a: Num, b: Num): NumResult {
  const bad = surface(a) ?? surface(b);
  if (bad) return bad;
  if (a.kind === "int" && b.kind === "int") {
    return { ok: true, value: intNum(a.value * b.value) };
  }
  const fa = toFloat(a);
  if (!fa.ok) return fa;
  const fb = toFloat(b);
  if (!fb.ok) return fb;
  return {
    ok: true,
    value: floatNum(
      (fa.value as { value: number }).value *
        (fb.value as { value: number }).value),
  };
}

function div(a: Num, b: Num): NumResult {
  const bad = surface(a) ?? surface(b);
  if (bad) return bad;
  if (a.kind === "int" && b.kind === "int") {
    if (b.value === 0n) {
      return {
        ok: false,
        error: "ZeroDivisionError",
        message: "division by zero",
      };
    }
    const quotient = rationalToFloat(a.value, b.value);
    if (!Number.isFinite(quotient)) {
      return {
        ok: false,
        error: "OverflowError",
        message: "integer division result too large for a float",
      };
    }
    return { ok: true, value: floatNum(quotient) };
  }
  const fa = toFloat(a);
  if (!fa.ok) return fa;
  const fb = toFloat(b);
  if (!fb.ok) return fb;
  const divisor = (fb.value as { value: number }).value;
  if (divisor === 0) {
    return {
      ok: false,
      error: "ZeroDivisionError",
      message: "float division by zero",
    };
  }
  return {
    ok: true,
    value: floatNum((fa.value as { value: number }).value / divisor),
  };
}

// Python float ** small int: overflow refuses, unlike
// float multiplication. JS ** is the correctly rounded
// power; the deleted C pow may differ by 1 ulp
// (registered deviation, counted in the differential).
function powInt(a: Num, exponent: number): NumResult {
  const bad = surface(a);
  if (bad) return bad;
  if (a.kind === "int") {
    return { ok: true, value: intNum(a.value ** BigInt(exponent)) };
  }
  const base = (a as { value: number }).value;
  const value = base ** exponent;
  if (!Number.isFinite(value) && Number.isFinite(base)) {
    return {
      ok: false,
      error: "OverflowError",
      message: "(34, 'Numerical result out of range')",
    };
  }
  return { ok: true, value: floatNum(value) };
}

// Exact three-way comparison; null when nan is involved
// (Python comparisons with nan are all false).
function compare(a: Num, b: Num): number | null {
  if (a.kind === "int" && b.kind === "int") {
    return a.value < b.value ? -1 : a.value > b.value ? 1 : 0;
  }
  if (a.kind === "float" && b.kind === "float") {
    if (Number.isNaN(a.value) || Number.isNaN(b.value)) return null;
    return a.value < b.value ? -1 : a.value > b.value ? 1 : 0;
  }
  const intSide = a.kind === "int" ? a : (b as { value: bigint });
  const floatSide = a.kind === "float" ? a : (b as { value: number });
  const flip = a.kind === "float" ? -1 : 1;
  const f = floatSide.value;
  if (Number.isNaN(f)) return null;
  if (f === Infinity) return -flip;
  if (f === -Infinity) return flip;
  let cmp: number;
  if (Number.isInteger(f)) {
    const fb = BigInt(f);
    cmp = intSide.value < fb ? -1 : intSide.value > fb ? 1 : 0;
  } else {
    cmp = intSide.value <= BigInt(Math.floor(f)) ? -1 : 1;
  }
  return cmp * flip;
}

// Python sum() over numeric values, CPython fast-path
// state machine verbatim: ints accumulate in a C long
// until overflow or a float arrives (first float
// flushes plainly, compensation starts at zero);
// float terms then Neumaier-compensate, C-long ints
// after the first float add plainly, and a big int
// (or C-long overflow) breaks to the general routine
// where remaining additions are plain Python adds.
const I64_MIN = -(2n ** 63n);
const I64_MAX = 2n ** 63n - 1n;

function sumValues(values: Num[]): NumResult {
  let mode: "int" | "float" | "general" = "int";
  let intAcc = 0n;
  let s = 0;
  let c = 0;
  let result: Num = intNum(0n);
  for (const value of values) {
    const bad = surface(value);
    if (bad) return bad;
    if (mode === "general") {
      const added = add(result, value);
      if (!added.ok) return added;
      result = added.value;
      continue;
    }
    if (value.kind === "int") {
      const fits = value.value >= I64_MIN && value.value <= I64_MAX;
      if (mode === "int") {
        const next = intAcc + value.value;
        if (fits && next >= I64_MIN && next <= I64_MAX) {
          intAcc = next;
        } else {
          mode = "general";
          result = intNum(next);
        }
      } else if (fits) {
        s += Number(value.value);
      } else {
        mode = "general";
        result = floatNum(c !== 0 && Number.isFinite(c) ? s + c : s);
        const added = add(result, value);
        if (!added.ok) return added;
        result = added.value;
      }
    } else {
      const x = (value as { value: number }).value;
      if (mode === "int") {
        s = Number(intAcc) + x;
        c = 0;
        mode = "float";
      } else {
        const t = s + x;
        if (Math.abs(s) >= Math.abs(x)) c += (s - t) + x;
        else c += (x - t) + s;
        s = t;
      }
    }
  }
  if (mode === "int") return { ok: true, value: intNum(intAcc) };
  if (mode === "general") return { ok: true, value: result };
  return {
    ok: true,
    value: floatNum(c !== 0 && Number.isFinite(c) ? s + c : s),
  };
}

function valuesOf(params: Obj, key = "values"): Num[] {
  const rows = Array.isArray(params[key]) ? params[key] : [];
  return rows.map(numFact);
}

function meanOf(values: Num[]): NumResult {
  if (values.length === 0) return { ok: true, value: floatNum(0) };
  const total = sumValues(values);
  if (!total.ok) return total;
  return div(total.value, intNum(BigInt(values.length)));
}

function stdOf(values: Num[]): NumResult {
  if (values.length < 2) return { ok: true, value: floatNum(0) };
  const mean = meanOf(values);
  if (!mean.ok) return mean;
  const terms: Num[] = [];
  for (const value of values) {
    const diff = sub(value, mean.value);
    if (!diff.ok) return diff;
    const squared = powInt(diff.value, 2);
    if (!squared.ok) return squared;
    terms.push(squared.value);
  }
  const total = sumValues(terms);
  if (!total.ok) return total;
  const variance = div(total.value, intNum(BigInt(values.length - 1)));
  if (!variance.ok) return variance;
  const v = (variance.value as { value: number }).value;
  if (v < 0) {
    return {
      ok: false,
      error: "ValueError",
      message: "math domain error",
    };
  }
  return { ok: true, value: floatNum(Math.sqrt(v)) };
}

function judgeMeteor(params: Obj): Obj {
  const ref = Array.isArray(params.ref) ? params.ref : [];
  const hyp = Array.isArray(params.hyp) ? params.hyp : [];
  const code = (v: unknown) =>
    typeof v === "number" && Number.isInteger(v) ? v : -1;
  const refCodes = ref.map(code);
  const hypCodes = hyp.map(code);
  if (refCodes.length === 0 || hypCodes.length === 0) {
    return { error: null, value: "0" };
  }
  const refCounter = new Map<number, number>();
  for (const token of refCodes) {
    refCounter.set(token, (refCounter.get(token) ?? 0) + 1);
  }
  const hypCounter = new Map<number, number>();
  for (const token of hypCodes) {
    hypCounter.set(token, (hypCounter.get(token) ?? 0) + 1);
  }
  let matches = 0;
  for (const [token, count] of hypCounter) {
    matches += Math.min(count, refCounter.get(token) ?? 0);
  }
  const precision = matches / hypCodes.length;
  const recall = matches / refCodes.length;
  if (precision === 0 || recall === 0) {
    return { error: null, value: "0" };
  }
  const beta = numFact(params.beta);
  const betaSquared = powInt(beta, 2);
  if (!betaSquared.ok) return err(betaSquared.error, betaSquared.message);
  const onePlus = add(intNum(1n), betaSquared.value);
  if (!onePlus.ok) return err(onePlus.error, onePlus.message);
  const numeratorStep = mul(onePlus.value, floatNum(precision));
  if (!numeratorStep.ok) return err(numeratorStep.error, numeratorStep.message);
  const numerator = mul(numeratorStep.value, floatNum(recall));
  if (!numerator.ok) return err(numerator.error, numerator.message);
  const denomStep = mul(betaSquared.value, floatNum(precision));
  if (!denomStep.ok) return err(denomStep.error, denomStep.message);
  const denominator = add(denomStep.value, floatNum(recall));
  if (!denominator.ok) return err(denominator.error, denominator.message);
  const fmean = div(numerator.value, denominator.value);
  if (!fmean.ok) return err(fmean.error, fmean.message);
  const matchedRef = new Set<number>();
  const matchedHyp = new Set<number>();
  for (let i = 0; i < hypCodes.length; i += 1) {
    for (let j = 0; j < refCodes.length; j += 1) {
      if (hypCodes[i] === refCodes[j] && !matchedRef.has(j)) {
        matchedRef.add(j);
        matchedHyp.add(i);
        break;
      }
    }
  }
  const sortedHyp = [...matchedHyp].sort((a, b) => a - b);
  let chunks = 1;
  for (let i = 1; i < sortedHyp.length; i += 1) {
    if (sortedHyp[i] !== sortedHyp[i - 1] + 1) chunks += 1;
  }
  const ratio = chunks / matches;
  const cubed = powInt(floatNum(ratio), 3);
  if (!cubed.ok) return err(cubed.error, cubed.message);
  const gamma = numFact(params.gamma);
  const penalty = mul(gamma, cubed.value);
  if (!penalty.ok) return err(penalty.error, penalty.message);
  const complement = sub(intNum(1n), penalty.value);
  if (!complement.ok) return err(complement.error, complement.message);
  const score = mul(fmean.value, complement.value);
  if (!score.ok) return err(score.error, score.message);
  return {
    error: null,
    value: encodeFloat((score.value as { value: number }).value),
  };
}

function judgeCost(params: Obj): Obj {
  const input = numFact(params.input_tokens);
  const output = numFact(params.output_tokens);
  const total = add(input, output);
  if (!total.ok) return err(total.error, total.message);
  const thousand = floatNum(1000);
  const inputPart = div(input, thousand);
  if (!inputPart.ok) return err(inputPart.error, inputPart.message);
  const inputCost = mul(inputPart.value, numFact(params.cost_per_1k_input));
  if (!inputCost.ok) return err(inputCost.error, inputCost.message);
  const outputPart = div(output, thousand);
  if (!outputPart.ok) return err(outputPart.error, outputPart.message);
  const outputCost = mul(
    outputPart.value, numFact(params.cost_per_1k_output));
  if (!outputCost.ok) return err(outputCost.error, outputCost.message);
  const cost = add(inputCost.value, outputCost.value);
  if (!cost.ok) return err(cost.error, cost.message);
  const latency = numFact(params.latency_ms);
  const badLatency = surface(latency);
  if (badLatency) return err(badLatency.error, badLatency.message);
  const cmp = compare(latency, intNum(0n));
  let tps: Num = floatNum(0);
  if (cmp !== null && cmp > 0) {
    const denom = div(latency, thousand);
    if (!denom.ok) return err(denom.error, denom.message);
    const rate = div(total.value, denom.value);
    if (!rate.ok) return err(rate.error, rate.message);
    tps = rate.value;
  }
  return {
    error: null,
    total: numOut(total.value),
    cost: encodeFloat((cost.value as { value: number }).value),
    tokens_per_second: encodeFloat((tps as { value: number }).value),
  };
}

function judgeMean(params: Obj): Obj {
  const mean = meanOf(valuesOf(params));
  if (!mean.ok) return err(mean.error, mean.message);
  return {
    error: null,
    value: encodeFloat((mean.value as { value: number }).value),
  };
}

function judgeStdDev(params: Obj): Obj {
  const std = stdOf(valuesOf(params));
  if (!std.ok) return err(std.error, std.message);
  return {
    error: null,
    value: encodeFloat((std.value as { value: number }).value),
  };
}

const Z_SCORES: Array<[number, number]> = [
  [0.9, 1.645],
  [0.95, 1.96],
  [0.99, 2.576],
];

function judgeConfidenceInterval(params: Obj): Obj {
  const values = valuesOf(params);
  if (values.length < 2) {
    return { error: null, degenerate: true };
  }
  const mean = meanOf(values);
  if (!mean.ok) return err(mean.error, mean.message);
  const std = stdOf(values);
  if (!std.ok) return err(std.error, std.message);
  const confidence = numFact(params.confidence);
  if (confidence.kind === "error") {
    return err(confidence.error, confidence.message);
  }
  let z = 1.96;
  if (confidence.kind === "float") {
    for (const [level, score] of Z_SCORES) {
      if (confidence.value === level) z = score;
    }
  }
  const meanValue = (mean.value as { value: number }).value;
  const stdValue = (std.value as { value: number }).value;
  const margin = z * stdValue / Math.sqrt(values.length);
  return {
    error: null,
    degenerate: false,
    lower: encodeFloat(meanValue - margin),
    upper: encodeFloat(meanValue + margin),
  };
}

function summaryOf(values: Num[], percentiles: Num[]): Obj {
  if (values.length === 0) {
    const zero = { t: "float", v: "0" };
    return {
      error: null,
      count: 0,
      mean: "0",
      std_dev: "0",
      min: zero,
      max: zero,
      p25: "0",
      p50: "0",
      p75: "0",
    };
  }
  const mean = meanOf(values);
  if (!mean.ok) return err(mean.error, mean.message);
  const std = stdOf(values);
  if (!std.ok) return err(std.error, std.message);
  let min = values[0];
  let max = values[0];
  for (const value of values.slice(1)) {
    const bad = surface(value);
    if (bad) return err(bad.error, bad.message);
    const belowMin = compare(value, min);
    if (belowMin !== null && belowMin < 0) min = value;
    const aboveMax = compare(value, max);
    if (aboveMax !== null && aboveMax > 0) max = value;
  }
  const badFirst = surface(values[0]);
  if (badFirst) return err(badFirst.error, badFirst.message);
  const pctOut: string[] = [];
  for (const pct of percentiles) {
    const bad = surface(pct);
    if (bad) return err(bad.error, bad.message);
    const asFloat = toFloat(pct);
    if (!asFloat.ok) return err(asFloat.error, asFloat.message);
    pctOut.push(encodeFloat((asFloat.value as { value: number }).value));
  }
  return {
    error: null,
    count: values.length,
    mean: encodeFloat((mean.value as { value: number }).value),
    std_dev: encodeFloat((std.value as { value: number }).value),
    min: numOut(min),
    max: numOut(max),
    p25: pctOut[0] ?? "0",
    p50: pctOut[1] ?? "0",
    p75: pctOut[2] ?? "0",
  };
}

function judgeSummary(params: Obj): Obj {
  return summaryOf(valuesOf(params), valuesOf(params, "percentiles"));
}

function judgeAllMetrics(params: Obj): Obj {
  const groups = Array.isArray(params.groups) ? params.groups : [];
  const summaries: Obj[] = [];
  for (const raw of groups) {
    const group = asObj(raw);
    const summary = summaryOf(
      valuesOf(group), valuesOf(group, "percentiles"));
    if (summary.error) return summary;
    summaries.push(summary);
  }
  return { error: null, summaries };
}

export interface EvaluationAggregateRequest {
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

export function dispatchEvaluationAggregate(
  request: EvaluationAggregateRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.evaluation_aggregate_space_id);
  switch (request.method) {
    case "meteor":
      return judgeMeteor(params);
    case "cost":
      return judgeCost(params);
    case "mean":
      return judgeMean(params);
    case "std_dev":
      return judgeStdDev(params);
    case "confidence_interval":
      return judgeConfidenceInterval(params);
    case "summary":
      return judgeSummary(params);
    case "all_metrics":
      return judgeAllMetrics(params);
    default:
      return fail(
        "unknown_method",
        `unknown evaluation aggregate method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EvaluationAggregateRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEvaluationAggregate(request),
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
