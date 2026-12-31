// Intel decision judgement core: the deterministic
// verdicts behind src/intelligence/decision.py --
// forecast_decision_gate sample / confidence /
// basis reasons and sensitive-action flag,
// score_options explicit-weight MCDA scoring and
// ranking, risk_signals threshold direction and
// sample probability notes, opportunity_cards
// dedupe outcome, staleness and relevance order;
// approval_required is always True and executed /
// contacted_anyone always False (this layer never
// executes or contacts). The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes (_common coercions,
// datetime parsing and arithmetic, equality and
// ordering comparisons) staged in the legacy
// order and extracting typed facts only: outcome
// enums, numeric values, comparison/truthiness
// booleans, probe error stages, codepoints and
// indices. Space, action, option id, criterion,
// signal name, title and source text and
// exception text never cross IPC; values and
// error text are rendered locally. A core outage
// fails closed: no verdict is fabricated either
// way. Production caller: gateway/intelligence_api
// decision endpoints.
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
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own decision
// guard, moved here verbatim. Quirks preserved:
// forecast reasons accumulate in legacy order and
// a sensitive action never executes; MCDA weights
// normalize over the final criterion order and
// ranking ties break by option id codepoints;
// risk probability is always null (rule signal
// only); opportunity cards dedupe on the
// normalized title/source key, stale is strictly
// over 30 days, and relevance order is stable.
// Narrowing registered: evil coercion, equality,
// hash and datetime hooks keep Python probes
// locally in legacy order, stopping at the first
// potential refusal; str-subclass ordering and
// set membership hooks are not reproduced beyond
// the adapter's exact-string probes.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: calls travel under the caller's
// real Space envelope; an invalid Space claim
// travels under global_legacy so this core, not
// a local copy, refuses it with the legacy error.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class IntelDecisionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "IntelDecisionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new IntelDecisionCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;
type Facts = Record<string, unknown>;

const MIN_FORECAST_SAMPLES = 8;
const MIN_RISK_SAMPLES = 5;
const STALE_DAYS = 30;

function asObj(value: unknown): Facts {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Facts)
    : {};
}

function invalid(): never {
  return fail("invalid_facts", "intel decision facts carry no verdict");
}

function num(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return invalid();
  }
  return value;
}

function int(value: unknown): number {
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return invalid();
  }
  return value;
}

function bool(value: unknown): boolean {
  if (typeof value !== "boolean") return invalid();
  return value;
}

function numArray(value: unknown): number[] {
  if (!Array.isArray(value)) return invalid();
  return value.map((v) => num(v));
}

function boolArray(value: unknown): boolean[] {
  if (!Array.isArray(value)) return invalid();
  return value.map((v) => bool(v));
}

// Python round(x, digits): round-half-even on the
// exact binary value. Decompose the double into a
// BigInt rational and round exactly.
function pyRound(value: number, digits: number): number {
  if (value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const negative = (bits >> 63n) === 1n;
  const exp = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let exponent: number;
  if (exp === 0) {
    exponent = -1074;
  } else {
    mantissa |= 1n << 52n;
    exponent = exp - 1075;
  }
  // scaled = |value| * 10^digits as a rational.
  let numerator = mantissa * 10n ** BigInt(digits);
  let denominator = 1n;
  if (exponent >= 0) {
    numerator <<= BigInt(exponent);
  } else {
    denominator <<= BigInt(-exponent);
  }
  let quotient = numerator / denominator;
  const remainder = numerator % denominator;
  const twice = remainder * 2n;
  if (twice > denominator ||
      (twice === denominator && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  const result = Number(quotient) / 10 ** digits;
  return negative ? -result : result;
}

function stopVerdict(params: Facts): Verdict | null {
  const stop = params.stop;
  if (stop === null || stop === undefined) return null;
  if (typeof stop !== "string" || !stop) return invalid();
  if (stop === "error") {
    const source = params.error_source;
    return typeof source === "string" && source
      ? { action: "raise", source }
      : invalid();
  }
  return { action: stop };
}

function forecastVerdict(params: Facts): Verdict {
  const samples = int(params.sample_count_capped);
  const sensitive = bool(params.sensitive);
  const reasons: string[] = [];
  if (samples < MIN_FORECAST_SAMPLES) {
    reasons.push("insufficient_samples");
  }
  let confidence: number | null = null;
  if (!bool(params.forecast_is_dict)) {
    reasons.push("forecast_missing");
  } else if (params.confidence_state === "none") {
    reasons.push("confidence_missing");
  } else if (params.confidence_state === "value") {
    confidence = num(params.confidence);
    if (confidence < 0.5) reasons.push("low_confidence");
  } else {
    return invalid();
  }
  if (bool(params.forecast_is_dict) &&
      !bool(params.basis_truthy)) {
    reasons.push("basis_missing");
  }
  return {
    action: "forecast",
    decision_ready: reasons.length === 0,
    reasons,
    confidence,
    approval_required: true,
    sensitive_action: sensitive,
    executed: false,
  };
}

function compareCodepoints(a: number[], b: number[]): number {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i += 1) {
    if (a[i] !== b[i]) return a[i] - b[i];
  }
  return a.length - b.length;
}

function scoreVerdict(params: Facts): Verdict {
  const weights = numArray(params.weight_values);
  const dropped = int(params.dropped);
  const matrix = params.score_matrix;
  if (!Array.isArray(matrix)) return invalid();
  const rows = matrix.map((row) => numArray(row));
  if (rows.some((row) => row.length !== weights.length)) {
    return invalid();
  }
  const codepoints = params.id_codepoints;
  if (!Array.isArray(codepoints) ||
      codepoints.length !== rows.length ||
      codepoints.some((c) => !Array.isArray(c) ||
        c.some((n) => typeof n !== "number" ||
          !Number.isInteger(n)))) return invalid();
  let total = 0;
  for (const w of weights) total += w;
  const norm = weights.map((w) => w / total);
  const scores: number[] = [];
  const breakdowns: number[][] = [];
  for (const row of rows) {
    let score = 0;
    const breakdown: number[] = [];
    for (let i = 0; i < norm.length; i += 1) {
      breakdown.push(pyRound(row[i] * norm[i], 6));
      score += row[i] * norm[i];
    }
    breakdowns.push(breakdown);
    scores.push(pyRound(score, 6));
  }
  const order = rows.map((_, i) => i).sort((x, y) => {
    if (scores[x] !== scores[y]) return scores[y] - scores[x];
    return compareCodepoints(
      codepoints[x] as number[], codepoints[y] as number[]);
  });
  return {
    action: "score",
    weights_norm: norm,
    order,
    scores,
    breakdowns,
    dropped_cross_space: dropped,
    recommendation_index: order.length ? order[0] : null,
    decided_by_hughes: false,
  };
}

function riskVerdict(params: Facts): Verdict {
  const values = numArray(params.values);
  const thresholds = numArray(params.thresholds);
  const above = boolArray(params.direction_above);
  const samplesRaw = params.samples_capped;
  if (!Array.isArray(samplesRaw)) return invalid();
  const samples = samplesRaw.map((v) => int(v));
  const dropped = int(params.dropped);
  const n = values.length;
  if (thresholds.length !== n || above.length !== n ||
      samples.length !== n) return invalid();
  const breached: boolean[] = [];
  const levels: string[] = [];
  const notes: string[] = [];
  const alerts: number[] = [];
  for (let i = 0; i < n; i += 1) {
    const hit = above[i]
      ? values[i] > thresholds[i]
      : values[i] < thresholds[i];
    breached.push(hit);
    levels.push(hit ? "alert" : "ok");
    if (hit) alerts.push(i);
    notes.push(samples[i] < MIN_RISK_SAMPLES
      ? "insufficient_samples"
      : "rule_signal_only_no_model");
  }
  return {
    action: "risk",
    breached,
    levels,
    probability: null,
    probability_notes: notes,
    alert_indices: alerts,
    dropped_cross_space: dropped,
    auto_action_taken: false,
    approval_required_for_action: true,
  };
}

function opportunityVerdict(params: Facts): Verdict {
  const outcomes = params.outcomes;
  if (!Array.isArray(outcomes) ||
      outcomes.some((o) => o !== "kept" && o !== "rejected")) {
    return invalid();
  }
  const ages = numArray(params.age_days);
  const relevance = numArray(params.relevance);
  const dropped = int(params.dropped);
  const kept = outcomes.filter((o) => o === "kept").length;
  if (ages.length !== kept || relevance.length !== kept) {
    return invalid();
  }
  const order = ages.map((_, i) => i).sort((x, y) => {
    if (relevance[x] !== relevance[y]) {
      return relevance[y] - relevance[x];
    }
    return ages[x] - ages[y];
  });
  return {
    action: "opportunity",
    order,
    age_days_rounded: ages.map((a) => pyRound(a, 3)),
    stale: ages.map((a) => a > STALE_DAYS),
    rejected: outcomes.length - kept,
    dropped_cross_space: dropped,
    contacted_anyone: false,
  };
}

function gate(params: Facts): Verdict {
  if (params.phase === "space") {
    const stop = stopVerdict(params);
    if (stop) return stop;
    if (params.space_kind === "ok") return { action: "continue" };
    if (params.space_kind === "not_str" ||
        params.space_kind === "blank") {
      return { action: "refuse_space" };
    }
    return invalid();
  }
  if (params.phase !== "body") {
    return fail(
      "unknown_phase",
      `unknown intel decision phase: ${String(params.phase)}`,
    );
  }
  const stop = stopVerdict(params);
  if (stop) return stop;
  switch (params.method_kind) {
    case "forecast":
      return forecastVerdict(params);
    case "score":
      return scoreVerdict(params);
    case "risk":
      return riskVerdict(params);
    case "opportunity":
      return opportunityVerdict(params);
    default:
      return invalid();
  }
}

export interface IntelDecisionRequest {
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

const METHODS = new Set([
  "forecast_decision_gate", "score_options",
  "risk_signals", "opportunity_cards",
]);

export function dispatchIntelDecision(
  request: IntelDecisionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.intel_decision_space_id);
  if (typeof request.method !== "string" ||
      !METHODS.has(request.method)) {
    return fail(
      "unknown_method",
      `unknown intel decision method: ${String(request.method)}`,
    );
  }
  return gate(params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as IntelDecisionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchIntelDecision(request),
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
