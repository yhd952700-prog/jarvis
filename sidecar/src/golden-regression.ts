// Golden regression core: the golden-task regression
// judgement (case-set validation order -- at least 8
// cases, then per case duplicate/empty id, supported
// metric set, regex/reference requirements, positive
// weight, threshold in [0,1]; status baseline-score
// typing with blocked/reasons recomputed against the
// current baseline; run verdict -- missing outputs,
// scorer unavailable/failed, invalid score, weighted
// score, must-pass failures, regression against
// baseline minus tolerance, no-baseline, blocked and
// baseline eligibility, in that reason order;
// generation-failure verdict; baseline-setting
// eligibility; provider presence/mock refusal and
// empty-answer refusal) as deterministic verdicts.
// This core stores nothing and reads nothing -- Python
// keeps the case set (prompts, references, regexes),
// model outputs, the scorer (llm_eval sole scoring
// authority) and the baseline ledger as single truth
// and passes typed facts only: metric enum facts, id
// group indices and empty/unhashable flags,
// weight/threshold/score/baseline/tolerance numeric
// facts, must-pass/presence/match booleans. Prompts,
// references, regexes, outputs, model names and ledger
// text never cross IPC; verdicts return indices /
// reason codes / scores and Python renders the
// original messages and applies ledger writes locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/evaluation/golden_regression.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// golden regression has ONE authority; the Python copy
// is deleted. Quirks preserved: a bool baseline/last
// score counts as a number (isinstance int) while a
// bool case score is invalid; NaN weight fails the
// positive check, NaN threshold fails the range check,
// NaN score is invalid; an unhashable truthy case id
// refuses as a type error while an empty one is the
// duplicate/empty verdict; status drops only exact
// "no_baseline" reasons when recomputing blocked, so a
// stale no-baseline reason alone does not block once a
// baseline exists; no-baseline blocks a scored run but
// keeps it eligible for the first baseline; must-pass
// failures are read from the partial per-case rows
// when scoring stops early; regression is strictly
// below baseline minus tolerance. Sidecar unavailable
// fails closed in Python: construction, status, run
// and baseline-setting raise instead of fabricating a
// score, a pass or a baseline (the golden gate reads
// that failure as blocked/unknown).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: this module has no Space binding, so calls
// travel under the global_legacy bucket; the signed
// envelope Space must match the params Space (enforced
// in server.ts), and a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class GoldenRegressionCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "GoldenRegressionCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new GoldenRegressionCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const SUPPORTED_METRICS = [
  "equals", "contains", "levenshtein", "is_json", "regex",
] as const;
const REFERENCE_METRICS = ["equals", "contains", "levenshtein"] as const;
const MIN_CASES = 8;

// Numeric fact: {kind:"number",value} finite,
// {kind:"special",special:"nan"|"inf"|"-inf"},
// {kind:"bool",value}, {kind:"other"} for anything
// whose content never crosses IPC. Returns the JS
// number Python arithmetic would have used, or null
// for "other" (callers decide type-error vs absent,
// matching the deleted Python judgement per site).
function numericValue(raw: unknown): number | null {
  const fact = asObj(raw);
  if (fact.kind === "number" && typeof fact.value === "number") {
    return fact.value;
  }
  if (fact.kind === "special") {
    if (fact.special === "nan") return NaN;
    if (fact.special === "inf" || fact.special === "overflow_inf") {
      return Infinity;
    }
    if (fact.special === "-inf" || fact.special === "overflow_-inf") {
      return -Infinity;
    }
    return null;
  }
  if (fact.kind === "bool") return fact.value === true ? 1 : 0;
  return null;
}

// Encode a verdict number so NaN/Infinity survive JSON
// (JSON.stringify would otherwise turn them into null,
// indistinguishable from no score / no baseline).
function encodeNumeric(value: number | null): Record<string, unknown> {
  if (value === null) return { kind: "none" };
  if (Number.isNaN(value)) return { kind: "special", special: "nan" };
  if (value === Infinity) return { kind: "special", special: "inf" };
  if (value === -Infinity) return { kind: "special", special: "-inf" };
  return { kind: "number", value };
}

function metricText(raw: unknown): string | null {
  const fact = asObj(raw);
  return fact.kind === "text" && typeof fact.text === "string"
    ? fact.text
    : null;
}

function rowsOf(params: Obj, key: string): Obj[] {
  return Array.isArray(params[key])
    ? (params[key] as unknown[]).map(asObj)
    : [];
}

function validateCases(params: Obj): Record<string, unknown> {
  const cases = rowsOf(params, "cases");
  if (cases.length < MIN_CASES) {
    return { ok: false, reason: "too_few", index: null };
  }
  const seenGroups = new Set<number>();
  for (let index = 0; index < cases.length; index += 1) {
    const row = cases[index];
    if (row.id_empty === true) {
      return { ok: false, reason: "duplicate_or_empty_id", index };
    }
    if (row.id_unhashable === true) {
      fail("type_error", "unhashable case id");
    }
    const group = row.id_group;
    if (typeof group !== "number" || !Number.isFinite(group)) {
      fail("invalid_fact", "id_group fact is malformed");
    }
    if (seenGroups.has(group)) {
      return { ok: false, reason: "duplicate_or_empty_id", index };
    }
    seenGroups.add(group);
    const metric = metricText(row.metric);
    if (metric === null
        || !(SUPPORTED_METRICS as readonly string[]).includes(metric)) {
      return { ok: false, reason: "unsupported_metric", index };
    }
    if (metric === "regex" && row.regex_present !== true) {
      return { ok: false, reason: "regex_needs_regex", index };
    }
    if ((REFERENCE_METRICS as readonly string[]).includes(metric)
        && row.reference_none === true) {
      return { ok: false, reason: "metric_needs_reference", index };
    }
    const weight = numericValue(row.weight);
    if (weight === null) fail("type_error", "weight is not a number");
    if (!(weight > 0)) {
      return { ok: false, reason: "weight_not_positive", index };
    }
    const threshold = numericValue(row.threshold);
    if (threshold === null) {
      fail("type_error", "threshold is not a number");
    }
    if (!(threshold >= 0 && threshold <= 1)) {
      return { ok: false, reason: "threshold_outside", index };
    }
  }
  return { ok: true, reason: null, index: null };
}

// Baseline score typing: int/float (bool included, the
// isinstance quirk) is a score; anything else is no
// baseline. A truthy non-dict baseline row crashed on
// .get in Python -- preserved as an attribute error.
function baselineScore(params: Obj): number | null {
  if (params.baseline_kind === "other") {
    fail("attribute_error", "baseline row is not a mapping");
  }
  const fact = asObj(params.baseline_score);
  if (fact.kind === "special"
      && (fact.special === "overflow_inf"
        || fact.special === "overflow_-inf")) {
    fail("overflow_error", "baseline score overflows float");
  }
  return numericValue(params.baseline_score);
}

function statusVerdict(params: Obj): Record<string, unknown> {
  const mustPass = Array.isArray(params.must_pass)
    ? params.must_pass
    : [];
  const baseline = baselineScore(params);
  if (params.last_kind === "other") {
    fail("attribute_error", "last run row is not a mapping");
  }
  const lastPresent = params.last_kind === "dict";
  let liveReasons = 0;
  let reasonsPresent = false;
  if (params.reasons_kind === "list") {
    const matches = Array.isArray(params.reason_is_no_baseline)
      ? params.reason_is_no_baseline
      : [];
    reasonsPresent = matches.length > 0;
    liveReasons = matches.filter((m) => m !== true).length;
  } else if (params.reasons_kind === "string") {
    // Iterating a string yields its characters, none of
    // which equals "no_baseline" whole.
    const length = params.reasons_length;
    if (typeof length !== "number" || !Number.isFinite(length)) {
      fail("invalid_fact", "reasons_length fact is malformed");
    }
    reasonsPresent = length > 0;
    liveReasons = length;
  } else if (params.reasons_kind === "other") {
    fail("type_error", "reasons is not iterable");
  }
  // Ledger integrity cross-check (2026-12-24 fail-open fix):
  // status must not trust the reasons summary alone. A baseline
  // row that is present but whose score is not a finite [0,1]
  // non-bool number, a last score of the same shape, a last run
  // flagged blocked, a must-pass case not passed, or a last
  // score below baseline - tolerance all block, even when the
  // stored reasons were cleared.
  const baselinePresent = params.baseline_present === true
    || baseline !== null;
  const baselineInvalid = baselinePresent
    && !scoreValid(params.baseline_score);
  const lastScore = numericValue(params.last_score);
  const lastScoreInvalid = lastPresent
    && params.last_score_is_none !== true
    && !scoreValid(params.last_score);
  const tolerance = numericValue(params.tolerance);
  const regressed = !baselineInvalid && baseline !== null
    && lastScore !== null && tolerance !== null
    && lastScore < baseline - tolerance;
  const perCase = Array.isArray(params.per_case) ? params.per_case : [];
  const mustFailed = perCase.filter((row) => {
    const r = asObj(row);
    return r.must_pass === true && r.passed_true !== true;
  }).length;
  // Freshness + model binding (2026-12-25 residual ④): an old
  // passed run must not gate forever, and a pass recorded for a
  // different model than the baseline (or than the caller's
  // expected current model) is not a pass for this model.
  // Facts are optional for legacy callers; the Python adapter
  // always sends them (age/max-age numeric facts, model
  // presence/match booleans -- model names never cross IPC).
  const maxAge = numericValue(params.max_age_seconds);
  let freshness: string | null = null;
  if (maxAge !== null && baselinePresent && lastPresent) {
    const age = numericValue(params.last_run_age_seconds);
    if (age === null || Number.isNaN(age) || age < -300) {
      freshness = "last_run_time_invalid";
    } else if (age > maxAge) {
      freshness = "stale_last_run";
    }
  }
  let modelBinding: string | null = null;
  if (lastPresent && params.baseline_model_present === true
      && params.models_match !== true) {
    modelBinding = "model_mismatch";
  } else if (params.expected_model_present === true
      && params.expected_matches !== true) {
    modelBinding = "model_mismatch";
  }
  const integrity = baselineInvalid ? "baseline_invalid"
    : lastScoreInvalid ? "last_score_invalid"
    : params.last_blocked === true ? "last_blocked"
    : mustFailed > 0 ? "must_pass_failed"
    : regressed ? "regression"
    : freshness ?? modelBinding;
  const blocked = baseline === null || !lastPresent
    || params.last_score_is_none === true || liveReasons > 0
    || integrity !== null;
  return {
    cases: mustPass.length,
    must_pass_cases: mustPass.filter((m) => m === true).length,
    baseline_score: encodeNumeric(baselineInvalid ? null : baseline),
    baseline_set: baselinePresent,
    blocked,
    integrity_code: integrity,
    reasons_source: integrity !== null && liveReasons === 0
      ? "integrity"
      : reasonsPresent
        ? "last"
        : baseline === null && !baselinePresent
          ? "no_baseline" : "empty",
  };
}

function scoreValid(raw: unknown): boolean {
  const fact = asObj(raw);
  if (fact.kind === "bool" || fact.kind === "other") return false;
  if (fact.kind === "special"
      && (fact.special === "overflow_inf"
        || fact.special === "overflow_-inf")) {
    // math.isnan(float(value)) overflowed in Python.
    fail("overflow_error", "score overflows float");
  }
  const value = numericValue(raw);
  return value !== null && !Number.isNaN(value)
    && value >= 0 && value <= 1;
}

function runVerdict(params: Obj): Record<string, unknown> {
  const state = typeof params.state === "string" ? params.state : "";
  const rows = rowsOf(params, "rows");
  const baseline = baselineScore(params);
  const tolerance = numericValue(params.tolerance);
  if (tolerance === null) fail("type_error", "tolerance is not a number");
  const reasonCodes: string[] = [];
  let score: number | null = null;
  if (state === "missing") {
    reasonCodes.push("missing_outputs");
  } else if (state === "scorer_unavailable") {
    reasonCodes.push("scorer_unavailable");
  } else if (state === "scoring_failed") {
    reasonCodes.push("scoring_failed");
  } else if (state === "invalid_score") {
    reasonCodes.push("invalid_score");
  } else if (state === "ok") {
    let weighted = 0;
    let totalWeight = 0;
    for (const row of rows) {
      const value = numericValue(row.value);
      const weight = numericValue(row.weight);
      if (value === null || weight === null) {
        fail("type_error", "score row is not numeric");
      }
      const weightFact = asObj(row.weight);
      if (weightFact.kind === "special"
          && (weightFact.special === "overflow_inf"
            || weightFact.special === "overflow_-inf")) {
        fail("overflow_error", "weight overflows float arithmetic");
      }
      weighted += value * weight;
      totalWeight += weight;
    }
    score = totalWeight ? weighted / totalWeight : null;
  } else {
    fail("unknown_state", `unknown run state: ${state}`);
  }
  const passed: boolean[] = [];
  const mustFailed: number[] = [];
  rows.forEach((row, index) => {
    const value = numericValue(row.value);
    const threshold = numericValue(row.threshold);
    if (value === null || threshold === null) {
      fail("type_error", "score row is not numeric");
    }
    const rowPassed = value >= threshold;
    passed.push(rowPassed);
    if (row.must_pass === true && !rowPassed) mustFailed.push(index);
  });
  if (mustFailed.length > 0) reasonCodes.push("must_pass_failed");
  const baselinePresent = params.baseline_present === true
    || baseline !== null;
  const baselineInvalid = baselinePresent
    && !scoreValid(params.baseline_score);
  if (baselineInvalid) reasonCodes.push("baseline_invalid");
  const regressed = !baselineInvalid && score !== null
    && baseline !== null && score < baseline - tolerance;
  if (regressed) reasonCodes.push("regression");
  if (baseline === null && !baselinePresent && score !== null) {
    reasonCodes.push("no_baseline");
  }
  // Model binding: a run by a different model than the
  // baseline's model (or with no model recorded against a
  // model baseline) never reads as a pass for the baseline
  // model, however high it scores. Bootstrap (no baseline
  // model yet) is unaffected: that run becomes the baseline.
  const modelMismatch = baselinePresent
    && params.baseline_model_present === true
    && params.models_match !== true;
  if (modelMismatch && score !== null) {
    reasonCodes.push("model_mismatch");
  }
  return {
    score: encodeNumeric(score),
    baseline_score: encodeNumeric(baselineInvalid ? null : baseline),
    blocked: reasonCodes.length > 0,
    eligible: score !== null && mustFailed.length === 0
      && !regressed && !baselineInvalid && !modelMismatch,
    passed,
    must_failed_indices: mustFailed,
    reason_codes: reasonCodes,
    regressed,
  };
}

export interface GoldenRegressionRequest {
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

export function dispatchGoldenRegression(
  request: GoldenRegressionRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.golden_regression_space_id);
  switch (request.method) {
    case "validate_cases":
      return validateCases(params);
    case "status":
      return statusVerdict(params);
    case "missing": {
      const present = Array.isArray(params.present) ? params.present : [];
      const missing: number[] = [];
      present.forEach((p, index) => {
        if (p !== true) missing.push(index);
      });
      return { missing_indices: missing };
    }
    case "validate_score":
      return { valid: scoreValid(params.value) };
    case "run":
      return runVerdict(params);
    case "generation_failure":
      return {
        score: encodeNumeric(null),
        baseline_score: encodeNumeric(baselineScore(params)),
        blocked: true,
        eligible: false,
      };
    case "set_baseline":
      if (params.last_kind === "other") {
        fail("attribute_error", "last run row is not a mapping");
      }
      // A stale run must not become the baseline either: when
      // freshness facts are supplied, the run's age must be a
      // valid number within the max age (same -300s skew).
      const maxAge = numericValue(params.max_age_seconds);
      const age = numericValue(params.last_run_age_seconds);
      const fresh = maxAge === null
        || (age !== null && !Number.isNaN(age)
          && age >= -300 && age <= maxAge);
      return {
        // Strict: eligible must be literal true and the score a
        // finite [0,1] non-bool number; a truthy string or an
        // out-of-range score must never write a baseline.
        ok: params.eligible_is_true === true
          && scoreValid(params.score) && fresh,
      };
    case "provider":
      return {
        ok: params.present === true
          && params.mock_in_type_name !== true,
      };
    case "provider_answer":
      return { ok: params.text_empty !== true };
    default:
      return fail(
        "unknown_method",
        `unknown golden regression method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as GoldenRegressionRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchGoldenRegression(request),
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
