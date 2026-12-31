// Verification verdict core: the S78 four-state verdict
// judgement (the success-flag extraction precedence -- a
// "success" key decides by its truthiness, else a "failed"
// key decides inverted, else the flag is ambiguous; no
// criteria maps flag true/false/ambiguous to
// verified/failed/unknown at score 1.0/0.0/0.0; criteria
// with an explicitly failed flag short-circuits to failed
// before any matching; a matched score >= 1.0 is verified,
// >= 0.7 is partial, else failed; the matched count is
// Python int(round(score * criteria_count)) with
// round-half-even on the exact double product) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the result/criteria/output
// content, the execution-kernel matching (Verifier), the
// mismatch detail lines and the reason text rendering as
// single truth and passes typed facts only: is-dict /
// has-success / success-truthiness / has-failed /
// failed-truthiness / has-criteria booleans, and the
// float() conversion outcome of the kernel score plus the
// criteria count. Result content, criteria keys/values,
// output, owner names, paths and credentials never cross
// IPC.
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
// src/ai/verification.py): the rules are JARVIS's own
// judgement, moved here verbatim so the verdict has ONE
// authority; the Python copy is deleted. Quirks
// preserved: the success key wins over the failed key
// when both are present, non-bool success/failed values
// decide by Python truthiness (encoded as a boolean fact
// in Python, where bool() itself may raise exactly as
// before), an ambiguous flag with criteria still goes to
// matching, NaN/inf scores compare false/true against
// the thresholds exactly as in Python and their
// round() errors (ValueError/OverflowError) surface as
// error facts the adapter re-raises, a float() score
// conversion error likewise, and the matched count is
// returned as an exact decimal string so a huge injected
// score never loses integer precision across JSON.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// verification verdict is process-global judgement over
// already-matched facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VerificationVerdictCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VerificationVerdictCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VerificationVerdictCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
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

interface ScoreFact {
  error: string | null;
  kind: string;
  value: number | null;
  negZero: boolean;
}

function asScore(raw: unknown): ScoreFact {
  const obj = asObj(raw);
  return {
    error: typeof obj.error === "string" ? obj.error : null,
    kind: typeof obj.kind === "string" ? obj.kind : "finite",
    value: typeof obj.value === "number" ? obj.value : null,
    negZero: obj.neg_zero === true,
  };
}

function scoreValue(fact: ScoreFact): number {
  if (fact.kind === "nan") return NaN;
  if (fact.kind === "inf") return Infinity;
  if (fact.kind === "-inf") return -Infinity;
  const value = fact.value ?? 0;
  return value === 0 && fact.negZero ? -0 : value;
}

// Python int(round(value)): round-half-even on the exact
// binary value, returned as an exact decimal string.
// Decompose the double into an exact BigInt rational.
function roundHalfEvenInt(value: number): string {
  if (value === 0) return "0";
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
  let rounded: bigint;
  if (exp >= 0) {
    rounded = mantissa << BigInt(exp);
  } else {
    const drop = BigInt(-exp);
    const kept = mantissa >> drop;
    const remainder = mantissa - (kept << drop);
    const half = 1n << (drop - 1n);
    rounded =
      remainder > half || (remainder === half && (kept & 1n) === 1n)
        ? kept + 1n
        : kept;
  }
  return (sign * rounded).toString();
}

function precheckVerdict(params: Obj): Obj {
  const isDict = params.is_dict === true;
  const hasSuccess = params.has_success === true;
  const successTruthy = params.success_truthy === true;
  const hasFailed = params.has_failed === true;
  const failedTruthy = params.failed_truthy === true;
  const hasCriteria = params.has_criteria === true;

  let flag: boolean | null;
  if (!isDict) flag = null;
  else if (hasSuccess) flag = successTruthy;
  else if (hasFailed) flag = !failedTruthy;
  else flag = null;

  if (!hasCriteria) {
    if (flag === true) {
      return {
        action: "verdict",
        flag,
        verdict: "verified",
        score: numFact(1),
        reason_kind: "no_criteria_success",
      };
    }
    if (flag === false) {
      return {
        action: "verdict",
        flag,
        verdict: "failed",
        score: numFact(0),
        reason_kind: "no_criteria_failed",
      };
    }
    return {
      action: "verdict",
      flag,
      verdict: "unknown",
      score: numFact(0),
      reason_kind: "no_criteria_ambiguous",
    };
  }
  if (flag === false) {
    return {
      action: "verdict",
      flag,
      verdict: "failed",
      score: numFact(0),
      reason_kind: "criteria_failed",
    };
  }
  return {
    action: "match",
    flag,
    verdict: null,
    score: null,
    reason_kind: null,
  };
}

function verdictVerdict(params: Obj): Obj {
  const fact = asScore(params.score);
  const count =
    typeof params.criteria_count === "number" ? params.criteria_count : 0;
  if (fact.error) {
    return {
      verdict: null,
      score: null,
      matched_count: null,
      reason_kind: "criteria_matched",
      error: fact.error,
    };
  }
  const score = scoreValue(fact);
  const verdict =
    score >= 1.0 ? "verified" : score >= 0.7 ? "partial" : "failed";
  const product = score * count;
  if (Number.isNaN(product)) {
    // Python round(nan) raises ValueError.
    return {
      verdict,
      score: numFact(score),
      matched_count: null,
      reason_kind: "criteria_matched",
      error: "ValueError",
    };
  }
  if (!Number.isFinite(product)) {
    // Python round(inf) raises OverflowError.
    return {
      verdict,
      score: numFact(score),
      matched_count: null,
      reason_kind: "criteria_matched",
      error: "OverflowError",
    };
  }
  return {
    verdict,
    score: numFact(score),
    matched_count: roundHalfEvenInt(product),
    reason_kind: "criteria_matched",
    error: null,
  };
}

export interface VerificationVerdictRequest {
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

export function dispatchVerificationVerdict(
  request: VerificationVerdictRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.verification_verdict_space_id);
  switch (request.method) {
    case "precheck":
      return precheckVerdict(params);
    case "verdict":
      return verdictVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown verification verdict method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VerificationVerdictRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchVerificationVerdict(request),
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
