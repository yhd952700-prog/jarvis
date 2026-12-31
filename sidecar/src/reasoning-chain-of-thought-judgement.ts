// Chain-of-thought reasoning judgement core:
// the deterministic verdicts behind
// ChainOfThought in
// src/ai/reasoning/chain_of_thought.py
// (exported via src/ai/reasoning/__init__.py)
// -- confidence clamping, strategy/metadata
// picks, premise membership first-error,
// correction target gate, finalize default
// premise filtering and confidence picks with
// contradiction discount, contradiction
// severity (0.8 negation / 0.5 quantifier),
// type-weighted auto-confidence, steps-by-type
// selection and trace premise numbering. The
// former Python judgement in
// chain_of_thought.py is deleted; this core is
// the ONE authority. It stores nothing and
// reads nothing -- Python probes only (list
// copy, dict membership, lower(), substring
// and overlap counts, equality, truthiness,
// formatting) and extracts typed facts.
// Content, premise and step-id text never
// cross IPC; the Python adapter refills the
// exact old values locally per this verdict.
// A core outage fails closed: no verdict is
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
// Python probe execution stays Python
// (membership, lower, substring/overlap and
// equality probes are not reimplemented here);
// only typed facts (booleans, numeric facts,
// type tags, probe outcomes) enter IPC.
// Narrowing registered: premises containers
// are list/tuple (the annotated shape) and
// confidence values are exact int/float/bool
// (other types are refused with the old
// TypeError shape; arbitrary numeric/evil
// objects with comparison hooks are not
// passed by any production caller). Quirks
// preserved: NaN confidence clamps to 1.0
// (Python min/max order), finalize
// auto-confidence is computed before the
// final step for the step and again after it
// for the overall score, a NaN overall with
// contradictions discounts to 0.0 (Python
// max order), default finalize premises
// exclude correction steps, contradiction
// pairs scan i<j in contents order, and a
// trace premises line prints even when no
// premise number resolves. Unknown methods
// and malformed facts are refused, never
// faked.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: chain-of-thought reasoning is not bound
// to a Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ReasoningChainOfThoughtCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ReasoningChainOfThoughtCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ReasoningChainOfThoughtCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function badFacts(fact: string): never {
  return fail(
    "bad_facts",
    `reasoning chain-of-thought fact ${fact} is not valid`);
}

function boolFact(
  params: Record<string, unknown>,
  name: string,
): boolean {
  const value = params[name];
  if (typeof value !== "boolean") return badFacts(name);
  return value;
}

function boolArray(value: unknown, name: string): boolean[] {
  if (!Array.isArray(value)) return badFacts(name);
  for (const item of value) {
    if (typeof item !== "boolean") return badFacts(name);
  }
  return value as boolean[];
}

// Numeric fact: exact int (decimal text, may
// exceed the safe range), finite float, NaN,
// infinities, bool, or a refused other type.
type Numeric =
  | { kind: "int"; text: string }
  | { kind: "float"; value: number }
  | { kind: "bool"; value: boolean }
  | { kind: "complex"; re: number; im: number }
  | { kind: "other"; typeName: string };

function numericFact(value: unknown, name: string): Numeric {
  const fact = asObj(value);
  if (fact.t === "int") {
    if (typeof fact.text !== "string"
        || !/^-?\d+$/.test(fact.text)) {
      return badFacts(name);
    }
    return { kind: "int", text: fact.text };
  }
  if (fact.t === "float") {
    if (typeof fact.v !== "number" || !Number.isFinite(fact.v)) {
      return badFacts(name);
    }
    return { kind: "float", value: fact.v };
  }
  if (fact.t === "nan") return { kind: "float", value: NaN };
  if (fact.t === "inf") {
    if (fact.sign !== 1 && fact.sign !== -1) return badFacts(name);
    return { kind: "float", value: fact.sign * Infinity };
  }
  if (fact.t === "bool") {
    if (typeof fact.v !== "boolean") return badFacts(name);
    return { kind: "bool", value: fact.v };
  }
  if (fact.t === "complex") {
    const re = numericFact(fact.re, name);
    const im = numericFact(fact.im, name);
    if (re.kind !== "float" || im.kind !== "float") {
      return badFacts(name);
    }
    return { kind: "complex", re: re.value, im: im.value };
  }
  if (fact.t === "other") {
    if (typeof fact.type_name !== "string" || !fact.type_name) {
      return badFacts(name);
    }
    return { kind: "other", typeName: fact.type_name };
  }
  return badFacts(name);
}

function numericOut(value: number): Record<string, unknown> {
  if (Number.isNaN(value)) return { t: "nan" };
  if (value === Infinity) return { t: "inf", sign: 1 };
  if (value === -Infinity) return { t: "inf", sign: -1 };
  return { t: "float", v: value };
}

// Python max(0.0, x) / min(1.0, x) order: a
// NaN second argument never wins.
function pyMax0(value: number): number {
  return value > 0.0 ? value : 0.0;
}

function clampConfidence(conf: Numeric): number | null {
  // Returns null for a refused other type.
  if (conf.kind === "other" || conf.kind === "complex") return null;
  if (conf.kind === "bool") return conf.value ? 1.0 : 0.0;
  if (conf.kind === "int") {
    const big = BigInt(conf.text);
    if (big >= 1n) return 1.0;
    if (big <= 0n) return 0.0;
    return 1.0;
  }
  // min(1.0, x) then max(0.0, ...): NaN -> 1.0.
  const capped = conf.value < 1.0 ? conf.value : 1.0;
  return pyMax0(capped);
}

interface Probe {
  outcome: "value" | "error";
  truthy: boolean;
}

function probeFact(value: unknown, name: string): Probe {
  const fact = asObj(value);
  if (fact.outcome !== "value" && fact.outcome !== "error") {
    return badFacts(name);
  }
  if (fact.outcome === "error") {
    if (fact.truthy !== undefined) return badFacts(name);
    return { outcome: "error", truthy: false };
  }
  if (typeof fact.truthy !== "boolean") return badFacts(name);
  return { outcome: "value", truthy: fact.truthy };
}

function judgeCreateStep(
  params: Record<string, unknown>,
): Verdict {
  const listOutcome = params.list_outcome;
  if (listOutcome !== "value" && listOutcome !== "error") {
    return badFacts("list_outcome");
  }
  const confidence = numericFact(params.confidence, "confidence");
  const strategy = probeFact(params.strategy_probe, "strategy_probe");
  const metadata = probeFact(params.metadata_probe, "metadata_probe");
  // Old order: list(premises) copy, confidence
  // clamp, strategy truthiness, metadata
  // truthiness.
  if (listOutcome === "error") {
    return { pick: "raise_probe", probe: "list" };
  }
  const clamped = clampConfidence(confidence);
  if (clamped === null) {
    return {
      pick: "raise_confidence",
      type_name: confidence.kind === "complex"
        ? "complex"
        : (confidence as { typeName: string }).typeName,
    };
  }
  if (strategy.outcome === "error") {
    return { pick: "raise_probe", probe: "strategy" };
  }
  if (metadata.outcome === "error") {
    return { pick: "raise_probe", probe: "metadata" };
  }
  return {
    pick: "create",
    confidence: clamped,
    strategy_pick: strategy.truthy ? "given" : "engine",
    metadata_pick: metadata.truthy ? "given" : "empty",
  };
}

function judgeInferenceStrategy(
  params: Record<string, unknown>,
): Verdict {
  const strategy = probeFact(params.strategy_probe, "strategy_probe");
  if (strategy.outcome === "error") {
    return { pick: "raise_probe", probe: "strategy" };
  }
  return { pick: strategy.truthy ? "given" : "engine" };
}

function judgeValidatePremises(
  params: Record<string, unknown>,
): Verdict {
  const membership = boolArray(params.membership, "membership");
  const probeError = boolFact(params, "probe_error");
  for (let i = 0; i < membership.length; i += 1) {
    if (!membership[i] && i !== membership.length - 1) {
      return badFacts("membership");
    }
  }
  if (probeError) {
    if (membership.some((m) => !m)) return badFacts("membership");
    return { pick: "raise_probe" };
  }
  if (membership.length && !membership[membership.length - 1]) {
    return { pick: "raise_at", index: membership.length - 1 };
  }
  return { pick: "ok" };
}

function judgeCorrectionTarget(
  params: Record<string, unknown>,
): Verdict {
  const outcome = params.outcome;
  if (outcome === "present") return { pick: "ok" };
  if (outcome === "absent") return { pick: "raise_unknown" };
  if (outcome === "error") return { pick: "raise_probe" };
  return badFacts("outcome");
}

function judgeFinalizePremises(
  params: Record<string, unknown>,
): Verdict {
  const isNone = boolFact(params, "premises_is_none");
  const isCorrection = boolArray(params.is_correction, "is_correction");
  if (!isNone) {
    if (isCorrection.length) return badFacts("is_correction");
    return { pick: "provided" };
  }
  const indices: number[] = [];
  isCorrection.forEach((correction, index) => {
    if (!correction) indices.push(index);
  });
  return { pick: "default", indices };
}

const TYPE_WEIGHTS: Record<string, number> = {
  premise: 1.0,
  inference: 1.0,
  sub_conclusion: 1.0,
  correction: 0.5,
  final_conclusion: 1.0,
};

function judgeAutoConfidence(
  params: Record<string, unknown>,
): Verdict {
  if (!Array.isArray(params.steps)) return badFacts("steps");
  let totalWeight = 0.0;
  let weightedSum = 0.0;
  let weightedImag = 0.0;
  let sawComplex = false;
  for (let i = 0; i < params.steps.length; i += 1) {
    const step = asObj(params.steps[i]);
    if (typeof step.type_tag !== "string" || !step.type_tag) {
      return badFacts("type_tag");
    }
    const typeError = step.type_probe_error;
    if (typeof typeError !== "boolean") {
      return badFacts("type_probe_error");
    }
    const confidence = numericFact(step.confidence, "confidence");
    // Old order per step: weight lookup (hash),
    // then confidence * weight.
    if (typeError) return { pick: "raise_probe", index: i };
    if (confidence.kind === "other") {
      return {
        pick: "raise_confidence_arith",
        index: i,
        type_name: confidence.typeName,
      };
    }
    let value: number;
    let imag = 0.0;
    if (confidence.kind === "complex") {
      sawComplex = true;
      value = confidence.re;
      imag = confidence.im;
    } else if (confidence.kind === "bool") {
      value = confidence.value ? 1 : 0;
    } else if (confidence.kind === "int") {
      value = Number(BigInt(confidence.text));
      if (!Number.isFinite(value)) {
        return { pick: "raise_overflow", index: i };
      }
    } else {
      value = confidence.value;
    }
    const weight = TYPE_WEIGHTS[step.type_tag] ?? 1.0;
    weightedSum += value * weight;
    weightedImag += imag * weight;
    totalWeight += weight;
  }
  if (!params.steps.length || totalWeight === 0) {
    return { pick: "value", value: numericOut(0.0) };
  }
  if (sawComplex) {
    return {
      pick: "value",
      value: {
        t: "complex",
        re: numericOut(weightedSum / totalWeight),
        im: numericOut(weightedImag / totalWeight),
      },
    };
  }
  return {
    pick: "value",
    value: numericOut(weightedSum / totalWeight),
  };
}

function judgeDetectContradictions(
  params: Record<string, unknown>,
): Verdict {
  const probeError = boolFact(params, "probe_error");
  const count = params.contents_count;
  if (typeof count !== "number" || !Number.isInteger(count)
      || count < 0) {
    return badFacts("contents_count");
  }
  if (!Array.isArray(params.pairs)) return badFacts("pairs");
  if (probeError) {
    if (params.pairs.length) return badFacts("pairs");
    return { pick: "raise_probe" };
  }
  const contradictions: Verdict[] = [];
  let lastA = -1;
  let lastB = -1;
  for (const raw of params.pairs) {
    const pair = asObj(raw);
    const a = pair.a;
    const b = pair.b;
    if (typeof a !== "number" || typeof b !== "number"
        || !Number.isInteger(a) || !Number.isInteger(b)
        || a < 0 || b >= count || a >= b
        || a < lastA || (a === lastA && b <= lastB)) {
      return badFacts("pairs");
    }
    lastA = a;
    lastB = b;
    if (!Array.isArray(pair.negation) || pair.negation.length !== 9) {
      return badFacts("negation");
    }
    if (!Array.isArray(pair.quantifier)
        || pair.quantifier.length !== 5) {
      return badFacts("quantifier");
    }
    let severity = 0.0;
    for (const rawNeg of pair.negation) {
      const neg = asObj(rawNeg);
      const posA = boolFact(neg, "pos_a");
      const negB = boolFact(neg, "neg_b");
      const negA = boolFact(neg, "neg_a");
      const posB = boolFact(neg, "pos_b");
      const overlapAb = neg.overlap_ab;
      const overlapBa = neg.overlap_ba;
      if ((overlapAb === null) === (posA && negB)
          || (overlapAb !== null && typeof overlapAb !== "boolean")) {
        return badFacts("overlap_ab");
      }
      if ((overlapBa === null) === (negA && posB)
          || (overlapBa !== null && typeof overlapBa !== "boolean")) {
        return badFacts("overlap_ba");
      }
      if (overlapAb === true || overlapBa === true) {
        severity = Math.max(severity, 0.8);
      }
    }
    for (const rawQuant of pair.quantifier) {
      const quant = asObj(rawQuant);
      const q1A = boolFact(quant, "q1_a");
      const q2B = boolFact(quant, "q2_b");
      const q2A = boolFact(quant, "q2_a");
      const q1B = boolFact(quant, "q1_b");
      if ((q1A && q2B) || (q2A && q1B)) {
        severity = Math.max(severity, 0.5);
      }
    }
    if (severity > 0) {
      contradictions.push({ a, b, severity });
    }
  }
  return { pick: "value", contradictions };
}

function judgeFinalizeOverall(
  params: Record<string, unknown>,
): Verdict {
  const present = boolFact(params, "confidence_present");
  if (!Array.isArray(params.severities)) {
    return badFacts("severities");
  }
  const severities: number[] = [];
  for (const item of params.severities) {
    if (typeof item !== "number" || !Number.isFinite(item)) {
      return badFacts("severities");
    }
    severities.push(item);
  }
  let base: Numeric;
  if (present) {
    if (params.auto !== null && params.auto !== undefined) {
      return badFacts("auto");
    }
    base = numericFact(params.confidence, "confidence");
  } else {
    if (params.confidence !== null
        && params.confidence !== undefined) {
      return badFacts("confidence");
    }
    base = numericFact(params.auto, "auto");
  }
  if (base.kind === "other" || base.kind === "complex") {
    return {
      pick: "raise_confidence_arith",
      type_name: base.kind === "complex" ? "complex" : base.typeName,
    };
  }
  if (!severities.length) {
    if (base.kind === "int") {
      return { pick: "value", value: { t: "int", text: base.text } };
    }
    if (base.kind === "bool") {
      return { pick: "value", value: { t: "bool", v: base.value } };
    }
    return { pick: "value", value: numericOut(base.value) };
  }
  let value: number;
  if (base.kind === "int") {
    value = Number(BigInt(base.text));
    if (!Number.isFinite(value)) {
      return { pick: "raise_overflow" };
    }
  } else if (base.kind === "bool") {
    value = base.value ? 1 : 0;
  } else {
    value = base.value;
  }
  const maxSeverity = Math.max(...severities);
  const overall = pyMax0(value * (1.0 - maxSeverity * 0.5));
  return { pick: "value", value: numericOut(overall) };
}

function judgeStepsByType(
  params: Record<string, unknown>,
): Verdict {
  const matches = boolArray(params.matches, "matches");
  const indices: number[] = [];
  matches.forEach((match, index) => {
    if (match) indices.push(index);
  });
  return { pick: "value", indices };
}

function judgeTracePlan(
  params: Record<string, unknown>,
): Verdict {
  const probeError = boolFact(params, "probe_error");
  if (!Array.isArray(params.steps)) return badFacts("steps");
  if (probeError) {
    if (params.steps.length) return badFacts("steps");
    return { pick: "raise_probe" };
  }
  const steps: Verdict[] = [];
  for (const raw of params.steps) {
    const step = asObj(raw);
    const premisesTruthy = boolFact(step, "premises_truthy");
    const justificationTruthy = boolFact(
      step, "justification_truthy");
    if (!Array.isArray(step.premise_matches)) {
      return badFacts("premise_matches");
    }
    const numbers: number[] = [];
    for (const rawMatches of step.premise_matches) {
      const matches = boolArray(rawMatches, "premise_matches");
      const found = matches.indexOf(true);
      if (found >= 0) numbers.push(found + 1);
    }
    steps.push({
      premise_numbers: numbers,
      include_premises: premisesTruthy,
      include_justification: justificationTruthy,
    });
  }
  return { pick: "value", steps };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "create_step") return judgeCreateStep(params);
  if (method === "inference_strategy") {
    return judgeInferenceStrategy(params);
  }
  if (method === "validate_premises") {
    return judgeValidatePremises(params);
  }
  if (method === "correction_target") {
    return judgeCorrectionTarget(params);
  }
  if (method === "finalize_premises") {
    return judgeFinalizePremises(params);
  }
  if (method === "auto_confidence") {
    return judgeAutoConfidence(params);
  }
  if (method === "detect_contradictions") {
    return judgeDetectContradictions(params);
  }
  if (method === "finalize_overall") {
    return judgeFinalizeOverall(params);
  }
  if (method === "steps_by_type") return judgeStepsByType(params);
  if (method === "trace_plan") return judgeTracePlan(params);
  return fail(
    "unknown_method",
    `unknown reasoning chain-of-thought method: ${method}`);
}

export interface ReasoningChainOfThoughtRequest {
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

export function dispatchReasoningChainOfThought(
  request: ReasoningChainOfThoughtRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.reasoning_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ReasoningChainOfThoughtRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true, result: dispatchReasoningChainOfThought(request),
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
