// Routing quality core: the cost-routing quality-loop
// judgement (a "light" grade lands in the light bucket,
// every other grade in hard; trials always count, a
// success counts only when not escalated, an escalation
// counts as a light failure; estimated savings accumulate
// round(..., 6) with a known-turns counter so unknown
// prices are never reported as zero; the light success
// rate is judged against the 0.8 quality baseline by the
// rate-judgement core and only a credible "regressed"
// verdict stops downgrading -- insufficient/inconclusive
// never blocks) as deterministic verdicts. This core
// stores nothing and reads nothing -- Python keeps the
// quality ledger file, its lock, timestamps and every
// untouched ledger key/row as single truth and passes
// typed facts only: grade-is-light / success / escalated
// booleans and int()/float() conversion-outcome facts for
// the counters and savings. User content, model ids/names,
// paths and credentials never cross IPC.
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
// src/ai/routing_quality.py): the rules are JARVIS's own
// judgement, moved here verbatim so the verdict has ONE
// authority; the Python copy is deleted. Quirks
// preserved: conversion errors surface in the old touch
// order (trials, then successes, then escalated, then
// state savings before the new savings value, then the
// known-turns counter; status judges the rate before the
// hard-row copy and only touches the savings float when
// known turns > 0), untouched counters keep their raw
// ledger values (only set fields are returned), counters
// travel as decimal text so huge ints survive IPC, and
// round-half-even at 6 decimals on the exact binary
// value (Python round). The Beta-posterior judgement
// itself stays the rate-judgement core's, imported here
// so one IPC call carries the whole status verdict.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// routing quality is process-global judgement, so calls
// travel under the global_legacy envelope bucket; the
// signed envelope Space must match the params Space
// (enforced in server.ts), and a payload claiming a
// Space must claim the envelope Space. Sidecar
// unavailable fails closed in Python: record/status
// raise, no verdict is fabricated (the light_allowed
// chat wrapper keeps its pre-existing fail-open-to-
// allowed contract, which never fabricates a verdict).

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

import {
  RateJudgementCoreError,
  dispatchRateJudgement,
} from "./rate-judgement.ts";

// Light-tier quality line: credible success below 80%
// stops downgrading.
const QUALITY_BASELINE = 0.8;
const SAFE_INT = 9007199254740991n;

export class RoutingQualityCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "RoutingQualityCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new RoutingQualityCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

interface IntFact {
  error: string | null;
  text: string | null;
}

function asIntFact(raw: unknown): IntFact {
  const obj = asObj(raw);
  return {
    error: typeof obj.error === "string" ? obj.error : null,
    text: typeof obj.text === "string" ? obj.text : null,
  };
}

interface FloatFact {
  error: string | null;
  kind: string;
  value: number | null;
  negZero: boolean;
}

function asFloatFact(raw: unknown): FloatFact {
  const obj = asObj(raw);
  return {
    error: typeof obj.error === "string" ? obj.error : null,
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
    negZero: obj.neg_zero === true,
  };
}

function floatValue(fact: FloatFact): number {
  if (fact.kind === "nan") return NaN;
  if (fact.kind === "inf") return Infinity;
  if (fact.kind === "-inf") return -Infinity;
  if (fact.negZero) return -0;
  return fact.value ?? 0;
}

interface NumFact {
  kind: string;
  value: number | null;
  neg_zero: boolean;
}

function numFact(value: number): NumFact {
  if (Number.isNaN(value)) return { kind: "nan", value: null, neg_zero: false };
  if (value === Infinity) return { kind: "inf", value: null, neg_zero: false };
  if (value === -Infinity) {
    return { kind: "-inf", value: null, neg_zero: false };
  }
  return {
    kind: "finite",
    value: value === 0 ? 0 : value,
    neg_zero: Object.is(value, -0),
  };
}

interface RowFact {
  kind: string;
  successes: IntFact;
  trials: IntFact;
  escalated: IntFact;
}

function asRow(raw: unknown): RowFact {
  const obj = asObj(raw);
  return {
    kind: typeof obj.kind === "string" ? obj.kind : "missing",
    successes: asIntFact(obj.successes),
    trials: asIntFact(obj.trials),
    escalated: asIntFact(obj.escalated),
  };
}

// Python round(value, 6): round-half-even on the exact
// binary value (same decomposition as model-pick.ts).
function round6(value: number): number {
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = bits >> 63n === 1n ? -1n : 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  let mantissa: bigint;
  let exp: number;
  if (expBits === 0) {
    mantissa = frac;
    exp = -1074;
  } else {
    mantissa = frac | (1n << 52n);
    exp = expBits - 1075;
  }
  const numerator = mantissa * 15625n;
  const shift = exp + 6;
  let rounded: bigint;
  if (shift >= 0) {
    rounded = numerator << BigInt(shift);
  } else {
    const drop = BigInt(-shift);
    const kept = numerator >> drop;
    const remainder = numerator - (kept << drop);
    const half = 1n << (drop - 1n);
    rounded =
      remainder > half || (remainder === half && (kept & 1n) === 1n)
        ? kept + 1n
        : kept;
  }
  if (rounded === 0n) return sign === -1n ? -0 : 0;
  return Number(sign * rounded) / 1e6;
}

function errorVerdict(error: string, message?: string): Obj {
  return { error, error_message: message ?? null };
}

// int(fact) + 1 as decimal text, or the conversion error
// name the deleted Python raised at this touch point.
function incremented(fact: IntFact): { text: string } | { error: string } {
  if (fact.error) return { error: fact.error };
  try {
    return { text: (BigInt(fact.text ?? "0") + 1n).toString() };
  } catch {
    return { error: "ValueError" };
  }
}

function recordVerdict(params: Obj): Obj {
  const bucket = params.grade_is_light === true ? "light" : "hard";
  const row = asRow(params[bucket]);
  // row.get(...) on a non-dict ledger row: AttributeError
  // before any counter conversion, as before.
  if (row.kind === "other") return errorVerdict("AttributeError");
  const trials = incremented(row.trials);
  if ("error" in trials) return errorVerdict(trials.error);
  let successesText: string | null = null;
  if (params.success === true && params.escalated !== true) {
    const successes = incremented(row.successes);
    if ("error" in successes) return errorVerdict(successes.error);
    successesText = successes.text;
  }
  let escalatedText: string | null = null;
  if (params.escalated === true) {
    const escalated = incremented(row.escalated);
    if ("error" in escalated) return errorVerdict(escalated.error);
    escalatedText = escalated.text;
  }
  let estimatedSavings: NumFact | null = null;
  let savingsKnownText: string | null = null;
  if (params.savings_present === true) {
    const stateSavings = asFloatFact(params.state_savings);
    if (stateSavings.error) return errorVerdict(stateSavings.error);
    const savings = asFloatFact(params.savings);
    if (savings.error) return errorVerdict(savings.error);
    estimatedSavings = numFact(
      round6(floatValue(stateSavings) + floatValue(savings)),
    );
    const known = incremented(asIntFact(params.savings_known));
    if ("error" in known) return errorVerdict(known.error);
    savingsKnownText = known.text;
  }
  return {
    error: null,
    error_message: null,
    bucket,
    trials_text: trials.text,
    successes_text: successesText,
    escalated_text: escalatedText,
    estimated_savings: estimatedSavings,
    savings_known_text: savingsKnownText,
  };
}

function countFactForRate(fact: IntFact): Obj {
  const exact = BigInt(fact.text ?? "0");
  if (exact <= SAFE_INT && exact >= -SAFE_INT) {
    return { t: "int", v: Number(exact) };
  }
  return { t: "bigint", text: exact.toString() };
}

function statusVerdict(params: Obj): Obj {
  const light = asRow(params.light);
  if (light.kind === "other") return errorVerdict("AttributeError");
  if (light.successes.error) return errorVerdict(light.successes.error);
  if (light.trials.error) return errorVerdict(light.trials.error);
  let judgement: Obj;
  try {
    judgement = dispatchRateJudgement({
      space_id: "global_legacy",
      method: "judge",
      params: {
        successes: countFactForRate(light.successes),
        trials: countFactForRate(light.trials),
        baseline: { t: "number", v: QUALITY_BASELINE },
      },
    });
  } catch (error) {
    if (error instanceof RateJudgementCoreError) {
      // judge_rate adapter mapping, preserved: rate_invalid
      // is ValueError, rate_overflow is OverflowError.
      return errorVerdict(
        error.reason === "rate_overflow" ? "OverflowError" : "ValueError",
        error.message,
      );
    }
    throw error;
  }
  // dict(state["hard"]) copy in the old return literal:
  // its conversion error surfaces after the rate judgement.
  const hardDictError =
    typeof params.hard_dict_error === "string"
      ? params.hard_dict_error
      : null;
  if (hardDictError) return errorVerdict(hardDictError);
  const known = asIntFact(params.savings_known);
  if (known.error) return errorVerdict(known.error);
  let knownExact: bigint;
  try {
    knownExact = BigInt(known.text ?? "0");
  } catch {
    return errorVerdict("ValueError");
  }
  let estimatedSavings: NumFact | null = null;
  if (knownExact > 0n) {
    const estimated = asFloatFact(params.estimated_savings);
    if (estimated.error) return errorVerdict(estimated.error);
    estimatedSavings = numFact(floatValue(estimated));
  }
  const updated = asFloatFact(params.updated_at);
  if (updated.error) return errorVerdict(updated.error);
  return {
    error: null,
    error_message: null,
    judgement: {
      successes_text: light.successes.text ?? "0",
      trials_text: light.trials.text ?? "0",
      baseline: judgement.baseline,
      rate: judgement.rate,
      posterior_mean: judgement.posterior_mean,
      ci_low: judgement.ci_low,
      ci_high: judgement.ci_high,
      prob_above_baseline: judgement.prob_above_baseline,
      verdict: judgement.verdict,
    },
    quality_baseline: QUALITY_BASELINE,
    // Only a credible drop below the quality line stops
    // downgrading; insufficient/inconclusive never blocks.
    light_allowed: judgement.verdict !== "regressed",
    estimated_savings_usd: estimatedSavings,
    savings_known_text: known.text ?? "0",
    updated_at: numFact(floatValue(updated)),
  };
}

export interface RoutingQualityRequest {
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

export function dispatchRoutingQuality(
  request: RoutingQualityRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.routing_quality_space_id);
  switch (request.method) {
    case "record":
      return recordVerdict(params);
    case "status":
      return statusVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown routing quality method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as RoutingQualityRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchRoutingQuality(request),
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
