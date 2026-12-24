// Percentile judgement core: the deterministic
// verdicts behind src/common/percentile.py --
// the method whitelist (linear / higher / nearest
// / inverted_cdf), the percent finite-number
// 0-100 gate, the sample-sequence kind gate
// (None/string/bytes/dict refused), the
// per-sample numeric/bool/finite/overflow gates,
// the empty-set zero rule and the result finite
// gate. The former Python judgement is deleted;
// this core is the ONE authority. It stores
// nothing and reads nothing -- Python probes
// staged in the old order, extracting typed facts
// only: kind tags, method label/hash/eq probe
// outcomes, finite/overflow/range booleans, probe
// error sources and the sample count. Sample
// values, text and records never cross IPC and
// are refilled locally; the numpy percentile
// interpolation stays Python probe/executor work
// (its -0.0 sign and overflow-lerp behaviour are
// executor legacy). A core outage fails closed:
// no verdict is fabricated.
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
// Python probes and the numpy execution stay
// Python; only their typed facts enter IPC.
// Quirks preserved: gates run in method, percent,
// sample-sequence, per-sample order (an unknown
// method never probes the percent, an illegal
// percent never probes the samples, empty input
// still refuses an illegal percent/method), a
// TypeError while iterating or converting a
// sample reads as "not a numeric sequence", and
// an unhashable or lying-eq method keeps the
// legacy frozenset-lookup outcome.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: percentile calls carry no Space of their
// own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PercentileCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PercentileCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PercentileCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(
  params: Record<string, unknown>,
): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts", "percentile error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

const METHODS = ["linear", "higher", "nearest", "inverted_cdf"];

function labelFact(
  params: Record<string, unknown>,
  key: string,
): string | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !METHODS.includes(value)) {
    return fail(
      "bad_facts", `percentile ${key} fact is not a method label`);
  }
  return value;
}

function judgeMethod(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const byValue = labelFact(params, "label_by_value");
  const byHash = labelFact(params, "label_by_hash");
  const eqClaim = params.eq_claim;
  if (eqClaim !== null && eqClaim !== undefined
      && typeof eqClaim !== "boolean") {
    return fail(
      "bad_facts", "percentile eq_claim is not boolean");
  }
  // Legacy frozenset lookup: a member is reached
  // only when the hash matches that member and
  // equality (value or a lying eq probe) holds.
  if (byValue !== null && byValue === byHash) {
    return { action: "continue", method: byValue };
  }
  if (eqClaim === true && byHash !== null) {
    return { action: "continue", method: byHash };
  }
  return { action: "raise_method" };
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
  phase: string,
): boolean {
  const value = params[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `percentile ${phase} ${key} is not boolean`);
  }
  return value;
}

function judgeFiniteNumber(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const kind = params.kind;
  if (kind !== "bool" && kind !== "int" && kind !== "float"
      && kind !== "other") {
    return fail(
      "bad_facts", `percentile ${phase} kind fact missing`);
  }
  if (kind === "bool" || kind === "other") {
    return { action: `raise_${phase}_kind` };
  }
  const floatError = params.float_error;
  if (floatError === "overflow") {
    return { action: `raise_${phase}_overflow` };
  }
  if (floatError === "type_error") {
    // A sample conversion TypeError was caught by
    // the legacy outer handler and read as "not a
    // numeric sequence"; the percent conversion
    // had no such handler (error_source covers it).
    if (phase === "sample") {
      return { action: "raise_not_sequence" };
    }
    return fail(
      "bad_facts", `percentile ${phase} float_error unexpected`);
  }
  if (floatError !== null && floatError !== undefined) {
    return fail(
      "bad_facts", `percentile ${phase} float_error fact missing`);
  }
  if (!boolFact(params, "finite", phase)) {
    return { action: `raise_${phase}_nonfinite` };
  }
  if (phase === "percent") {
    if (boolFact(params, "below_zero", phase)
        || boolFact(params, "above_hundred", phase)) {
      return { action: "raise_percent_range" };
    }
  }
  return { action: "continue" };
}

function judgeValues(
  params: Record<string, unknown>,
): Verdict {
  const kind = params.kind;
  if (kind !== "none" && kind !== "str" && kind !== "bytes"
      && kind !== "dict" && kind !== "other") {
    return fail(
      "bad_facts", "percentile values kind fact missing");
  }
  if (kind !== "other") {
    return { action: "raise_not_sequence" };
  }
  return { action: "continue" };
}

function judgeIter(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const outcome = params.outcome;
  if (outcome === "type_error") {
    return { action: "raise_not_sequence" };
  }
  if (outcome !== "ok" && outcome !== "done") {
    return fail(
      "bad_facts", "percentile iter outcome fact missing");
  }
  return { action: "continue" };
}

function judgePlan(
  params: Record<string, unknown>,
): Verdict {
  const count = params.count;
  if (typeof count !== "number"
      || !Number.isInteger(count) || count < 0) {
    return fail(
      "bad_facts", "percentile count fact is not a count");
  }
  // Empty set returns 0.0 without touching the
  // executor; a non-empty set computes.
  if (count === 0) {
    return { action: "return_zero" };
  }
  return { action: "compute", count };
}

function judgeResult(
  params: Record<string, unknown>,
): Verdict {
  if (!boolFact(params, "finite", "result")) {
    return { action: "raise_result_nonfinite" };
  }
  return { action: "continue" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "percentile") {
    return fail(
      "unknown_method",
      `unknown percentile method: ${method}`);
  }
  switch (params.phase) {
    case "method":
      return judgeMethod(params);
    case "percent":
      return judgeFiniteNumber("percent", params);
    case "values":
      return judgeValues(params);
    case "iter":
      return judgeIter(params);
    case "sample":
      return judgeFiniteNumber("sample", params);
    case "plan":
      return judgePlan(params);
    case "result":
      return judgeResult(params);
    default:
      return fail(
        "unknown_phase",
        `unknown percentile phase: ${String(params.phase)}`);
  }
}

export interface PercentileRequest {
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

export function dispatchPercentile(
  request: PercentileRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.percentile_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PercentileRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPercentile(request),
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
