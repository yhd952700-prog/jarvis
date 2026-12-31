// Survey analysis judgement core: the deterministic
// verdicts behind src/data_ops/survey_analysis.py --
// Space gate, question id/type/options/scale gates,
// responses and min_sample gates, small-sample
// suppression, choice counts/percents, scale
// validity and mean/median/min/max, and text
// answered/average/sample selection. The former
// Python judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing --
// Python probes staged in the old order, extracting
// typed facts only: truthiness/membership/equality
// booleans, counts, option identity indices, exact
// scale numeric values and text lengths. Space text
// (beyond the envelope), question ids/types, option
// text, answer content and text samples never cross
// IPC and are refilled locally; email/phone
// redaction of samples stays Python probe/executor
// work. A core outage fails closed: no verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python truthiness/membership/equality/hash/regex
// probes and exception formatting stay Python; only
// their typed facts enter IPC. Quirks preserved:
// validation strips question id/type but analysis
// keys and branches on the raw values (a padded
// type falls through to the text branch), text
// answered can drop below min_sample unsuppressed,
// duplicate options collapse to first occurrence,
// scale bounds may be NaN/infinite at define time
// (NaN bounds then invalidate every answer), and
// percents/means/averages use Python round-half-even
// on the exact binary value. Narrowings registered:
// a lying rich comparison on an int-subclass
// min_sample is not honoured (exact stored value
// decides; the probe still runs for order), and
// median ordering when a mutated second float()
// yields NaN follows this core's comparator, not
// CPython Timsort's inconsistent-comparison order.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: calls are Space-scoped under the stripped
// caller Space envelope; a blank Space claim
// travels under global_legacy for the legacy
// refusal; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SurveyAnalysisCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SurveyAnalysisCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SurveyAnalysisCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `survey analysis fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `survey analysis fact ${key} is not boolean`);
  }
  return value;
}

function requiredBool(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = nullableBoolFact(fact, key);
  if (value === null) {
    return fail(
      "bad_facts", `survey analysis ${key} fact missing`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `survey analysis fact ${key} is not a count`);
  }
  return value;
}

// Exact double from the adapter's repr text fact.
function floatFact(value: unknown): number {
  const raw = asObj(value);
  switch (raw.cls) {
    case "nan":
      return Number.NaN;
    case "inf":
      return Number.POSITIVE_INFINITY;
    case "-inf":
      return Number.NEGATIVE_INFINITY;
    case "finite": {
      if (typeof raw.text !== "string" || !raw.text) {
        return fail(
          "bad_facts", "survey analysis float fact has no text");
      }
      const parsed = Number(raw.text);
      if (!Number.isFinite(parsed)) {
        return fail(
          "bad_facts", "survey analysis float fact is not finite");
      }
      return parsed;
    }
    default:
      return fail(
        "bad_facts", "survey analysis float fact has no class");
  }
}

function encodeStat(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Number.POSITIVE_INFINITY) return "inf";
  if (value === Number.NEGATIVE_INFINITY) return "-inf";
  if (Object.is(value, -0)) return "-0.0";
  return String(value);
}

// Python round(value, digits): round-half-even on the
// exact binary value, nearest double to the result.
function pyRound(value: number, digits: number): number {
  if (!Number.isFinite(value) || value === 0) return value;
  const view = new DataView(new ArrayBuffer(8));
  view.setFloat64(0, value);
  const bits = view.getBigUint64(0);
  const sign = (bits >> 63n) === 1n ? -1n : 1n;
  const rawExp = Number((bits >> 52n) & 0x7ffn);
  let mantissa = bits & ((1n << 52n) - 1n);
  let exp: number;
  if (rawExp === 0) {
    exp = -1074;
  } else {
    mantissa |= 1n << 52n;
    exp = rawExp - 1075;
  }
  // scaled = |value| * 10^digits = mantissa * 5^digits
  // * 2^(exp+digits), an exact rational.
  let numerator = mantissa * 5n ** BigInt(digits);
  let denominator = 1n;
  const shift = exp + digits;
  if (shift >= 0) {
    numerator <<= BigInt(shift);
  } else {
    denominator <<= BigInt(-shift);
  }
  let quotient = numerator / denominator;
  const remainder = numerator % denominator;
  const twice = remainder * 2n;
  if (twice > denominator
      || (twice === denominator && quotient % 2n === 1n)) {
    quotient += 1n;
  }
  return Number(`${sign * quotient}e-${digits}`);
}

function judgeQuestionGate(
  fact: Record<string, unknown>, index: number,
): Verdict | null {
  if (!boolFact(fact, "is_dict")) {
    return { action: "refuse_question_dict", index };
  }
  if (!boolFact(fact, "qid_nonempty")
      || requiredBool(fact, "qid_seen")
      || !requiredBool(fact, "qtype_in_types")) {
    return { action: "refuse_id_type", index };
  }
  if (boolFact(fact, "eq_choice")
      && !requiredBool(fact, "options_truthy")) {
    return { action: "refuse_options", index };
  }
  if (boolFact(fact, "eq_scale")) {
    if (requiredBool(fact, "scale_parse_error")) {
      return { action: "refuse_scale_parse", index };
    }
    const low = floatFact(fact.check_low);
    const high = floatFact(fact.check_high);
    if (low >= high) {
      return { action: "refuse_scale_range", index };
    }
  }
  return null;
}

function judgeChoice(
  fact: Record<string, unknown>, answered: number,
  questionIndex: number,
): Verdict {
  const choice = asObj(fact.choice);
  const keyErrorAt = choice.key_error_at;
  if (keyErrorAt !== null && keyErrorAt !== undefined) {
    return {
      action: "raise_key_error",
      question_index: questionIndex,
      answer_index: intFact(choice, "key_error_at"),
    };
  }
  const unique = intFact(choice, "unique_count");
  const counts = new Array<number>(unique).fill(0);
  let invalid = 0;
  for (const entry of asArr(choice.answers)) {
    if (entry === null) {
      invalid += 1;
    } else if (typeof entry === "number"
        && Number.isInteger(entry)
        && entry >= 0 && entry < unique) {
      counts[entry] += 1;
    } else {
      return fail(
        "bad_facts", "survey analysis choice index out of range");
    }
  }
  const valid = counts.reduce((sum, count) => sum + count, 0);
  const percents = counts.map((count) => (
    valid ? pyRound(count / valid * 100, 1) : 0.0
  ));
  return {
    kind: "choice", answered, suppressed: false,
    counts, invalid, percents,
  };
}

function judgeScale(
  fact: Record<string, unknown>, answered: number,
): Verdict {
  const scale = asObj(fact.scale);
  const values: number[] = [];
  let invalid = 0;
  for (const raw of asArr(scale.answers)) {
    const answer = asObj(raw);
    const kind = answer.kind;
    if (kind !== "bool" && kind !== "int"
        && kind !== "float" && kind !== "other") {
      return fail(
        "bad_facts", "survey analysis scale answer has no kind");
    }
    const usable = (kind === "int" || kind === "float")
      && requiredBool(answer, "low_le")
      && requiredBool(answer, "le_high");
    if (usable) {
      values.push(floatFact(answer.value));
    } else {
      invalid += 1;
    }
  }
  if (values.length === 0) {
    return {
      kind: "scale_empty", answered, suppressed: false,
      count: 0, invalid,
    };
  }
  let sum = 0;
  for (const value of values) sum += value;
  const mean = pyRound(sum / values.length, 4);
  const sorted = [...values].sort(
    (a, b) => (a < b ? -1 : a > b ? 1 : 0));
  const middle = Math.floor(sorted.length / 2);
  const median = sorted.length % 2 === 1
    ? sorted[middle]
    : (sorted[middle - 1] + sorted[middle]) / 2;
  let min = values[0];
  let max = values[0];
  for (const value of values) {
    if (value < min) min = value;
    if (value > max) max = value;
  }
  return {
    kind: "scale", answered, suppressed: false,
    count: values.length, invalid,
    mean: encodeStat(mean), median: encodeStat(median),
    min: encodeStat(min), max: encodeStat(max),
  };
}

function judgeText(
  fact: Record<string, unknown>,
): Verdict {
  const text = asObj(fact.text);
  const lengths = asArr(text.lengths).map((entry) => {
    if (typeof entry !== "number" || !Number.isInteger(entry)
        || entry < 0) {
      return fail(
        "bad_facts", "survey analysis text length is not a count");
    }
    return entry;
  });
  const total = lengths.reduce((sum, length) => sum + length, 0);
  return {
    kind: "text", answered: lengths.length, suppressed: false,
    avg_chars: lengths.length
      ? pyRound(total / lengths.length, 1) : 0.0,
    sample_count: Math.min(5, lengths.length),
  };
}

function judgeAnalyze(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "space_nonempty")) {
    return { action: "refuse_space" };
  }
  if (!boolFact(params, "questions_is_list")) {
    return { action: "refuse_questions" };
  }
  const questionsLen = intFact(params, "questions_len");
  if (questionsLen > 100) {
    return { action: "refuse_questions" };
  }
  const questionFacts = asArr(params.questions);
  for (let index = 0; index < questionFacts.length; index += 1) {
    const refusal = judgeQuestionGate(
      asObj(questionFacts[index]), index);
    if (refusal) return refusal;
  }
  if (questionFacts.length !== questionsLen) {
    return fail(
      "bad_facts", "survey analysis question facts short");
  }
  if (!boolFact(params, "responses_is_list")) {
    return { action: "refuse_responses" };
  }
  const responsesLen = intFact(params, "responses_len");
  if (responsesLen > 10000) {
    return { action: "refuse_responses" };
  }
  if (!boolFact(params, "min_sample_is_int")) {
    return { action: "refuse_min_sample" };
  }
  const minSampleText = params.min_sample_text;
  if (typeof minSampleText !== "string"
      || !/^-?\d+$/.test(minSampleText)) {
    return fail(
      "bad_facts", "survey analysis min_sample fact is not decimal");
  }
  const minSample = BigInt(minSampleText);
  if (minSample < 1n) {
    return { action: "refuse_min_sample" };
  }
  if (!boolFact(params, "responses_all_dict")) {
    return { action: "refuse_response_dict" };
  }
  const analysisFacts = asArr(params.analysis);
  if (analysisFacts.length > questionsLen) {
    return fail(
      "bad_facts", "survey analysis analysis facts overlong");
  }
  const questions: Verdict[] = [];
  for (let index = 0; index < analysisFacts.length; index += 1) {
    const fact = asObj(analysisFacts[index]);
    const answered = intFact(fact, "answered");
    if (BigInt(answered) < minSample) {
      questions.push({
        kind: "suppressed", answered, suppressed: true,
      });
      continue;
    }
    if (boolFact(fact, "eq_choice_raw")) {
      const verdict = judgeChoice(fact, answered, index);
      if (verdict.action === "raise_key_error") return verdict;
      questions.push(verdict);
    } else if (boolFact(fact, "eq_scale_raw")) {
      questions.push(judgeScale(fact, answered));
    } else {
      questions.push(judgeText(fact));
    }
  }
  if (analysisFacts.length !== questionsLen) {
    return fail(
      "bad_facts", "survey analysis analysis facts short");
  }
  return {
    action: "ok", response_count: responsesLen, questions,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "survey_analysis") {
    return fail(
      "unknown_method",
      `unknown survey analysis method: ${method}`);
  }
  return judgeAnalyze(params);
}

export interface SurveyAnalysisRequest {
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

export function dispatchSurveyAnalysis(
  request: SurveyAnalysisRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.survey_analysis_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SurveyAnalysisRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSurveyAnalysis(request),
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
