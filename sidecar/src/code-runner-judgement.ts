// Code-runner judgement core: the deterministic
// verdicts behind CodeRunnerTool._execute in
// src/ai/tools/builtin.py -- the timeout clamp
// selection max(1, int(timeout)) evaluated twice
// (backend construction, then execute call), the
// backend availability gate with its reason
// fallback form, the execution outcome dispatch
// (success, REJECTED disallowed prefix, else
// execution error) with its message fallback
// form (error or status value), and the result
// form selection (raw output, literal-parsed
// value, or raw fallback). The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes (int()
// conversion, availability and reason probes,
// success/error/status probes, literal parsing)
// and the sandbox execution as the data plane,
// passing typed facts only (probe booleans,
// exact integer facts, probe error sources); the
// code, the Space id and the output text never
// cross, the error text is refilled locally from
// the verdict returned here. A probe exception
// is re-raised locally from the source this core
// selects in the old evaluation order. A core
// outage fails closed and no code-runner verdict
// is fabricated. Cold path only: one judgement
// per tool phase, never a per-row loop.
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
// judgement): the rules are JARVIS's own code
// runner contract, moved here verbatim. Quirks
// preserved: the timeout is clamped by
// max(1, int(timeout)) twice, once for the
// backend default and once for the execute call,
// so a stateful int() probe is consulted twice
// and the two clamps can differ; int() cuts
// toward zero locally, so 0.9 and -5 both clamp
// to 1 and 5.9 becomes 5; the unavailable reason
// falls back to the literal RestrictedPython
// text iff the reason probe is falsy; a failed
// execution message is the error iff truthy else
// the status value, and only an exact REJECTED
// status earns the disallowed-pattern prefix,
// every other failure is a plain execution
// error; a falsy raw output is returned as-is
// without literal parsing, a truthy raw output
// is literal-parsed and a ValueError/SyntaxError
// parse failure falls back to the raw string.
// Narrowing registered: non-standard operands
// (evil int()/truthiness/equality probes, an
// int() result that is not an exact int, evil
// availability/reason/success/error/status
// probes, and Python literal parsing itself)
// keep their Python probes locally in the old
// order and this core selects the error source /
// verdict form for the extracted facts; an exact
// int operand crosses as a decimal-string typed
// fact and the clamp itself is exact BigInt
// arithmetic here, matching Python max(1, v)
// including huge ints.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses;
// the caller's Space id is resolved and consumed
// locally by the sandbox gate and never crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CodeRunnerCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CodeRunnerCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CodeRunnerCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

const SOURCES = new Set([
  "int_probe", "max_probe", "availability_probe",
  "outcome_probe", "result_probe",
]);

function raiseSource(source: unknown): Verdict {
  // runner-check-d: an arbitrary/secret/huge source was
  // echoed verbatim into the verdict and caller error.
  if (typeof source !== "string" || !SOURCES.has(source)) {
    return fail("bad_fact", "unknown code runner error source");
  }
  return { action: "raise", source };
}

function timeoutOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.local === true) return { action: "local" };
  // Exact int fact: {kind:"int", value:"<decimal>"}.
  // Python max(1, v) with exact BigInt arithmetic.
  const fact = asObj(params.value);
  // runner-check-d: unbounded digit strings went straight
  // into BigInt; garbage crashed with an echoing error.
  if (
    fact.kind !== "int" ||
    typeof fact.value !== "string" ||
    !/^-?(0|[1-9][0-9]{0,4095})$/.test(fact.value)
  ) {
    return fail("bad_fact", "code runner int fact is malformed");
  }
  const value = BigInt(fact.value);
  const clamped = value > 1n ? value : 1n;
  return { action: "clamped", value: clamped.toString() };
}

function availabilityOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.available === true) return { action: "proceed" };
  return params.reason_truthy === true
    ? { action: "unavailable_reason" }
    : { action: "unavailable_default" };
}

function outcomeOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.success === true) return { action: "proceed" };
  const msgForm =
    params.error_truthy === true ? "error" : "status_value";
  return params.rejected === true
    ? { action: "rejected", msg_form: msgForm }
    : { action: "failed", msg_form: msgForm };
}

function resultFormOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.raw_truthy !== true) return { action: "raw" };
  return params.parse_outcome === "parsed"
    ? { action: "parsed" }
    : { action: "fallback_raw" };
}

export interface CodeRunnerRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value =
    typeof claimed === "string" && claimed.length <= 320
      ? claimed.trim()
      : "\u0000";
  if (value && value !== envelope) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchCodeRunner(
  request: CodeRunnerRequest,
): Record<string, unknown> {
  const req = asObj(request);
  const envelopeSpace =
    typeof req.space_id === "string" && req.space_id.length <= 320
      ? req.space_id.trim()
      : "";
  if (
    !envelopeSpace ||
    envelopeSpace.length > 256 ||
    /[\s\u0000-\u001f\u007f-\u009f]/.test(envelopeSpace)
  ) {
    fail("space_missing", "space_id is required");
  }
  const params = asObj(req.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.code_runner_space_id);
  switch (req.method) {
    case "code_runner_judgement":
      switch (params.phase) {
        case "timeout_first":
        case "timeout_second":
          return timeoutOp(params);
        case "availability":
          return availabilityOp(params);
        case "outcome":
          return outcomeOp(params);
        case "result_form":
          return resultFormOp(params);
        default:
          return fail("bad_phase", "unknown code runner phase");
      }
    default:
      return fail("unknown_method", "unknown code runner method");
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(readFileSync(0, "utf8")) as CodeRunnerRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchCodeRunner(request) }),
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
