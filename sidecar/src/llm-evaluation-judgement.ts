// LLM evaluation validation judgement core: the
// deterministic verdict behind local heuristic
// evaluation (src/evaluation/llm_eval.py
// score_local / record_score, gateway usage
// llm evaluation score endpoint and golden regression
// scoring) -- metric five-class whitelist,
// output string gate, reference required for
// equals/contains/levenshtein, opik import gate
// before the regex-pattern gate, score failure
// wrap, finite-value gate, result name fallback,
// record space non-empty, and dataset/model/actor
// 128-char record-field cuts. This core stores
// nothing and reads nothing -- Python keeps
// metric/output/reference/regex/result text and
// passes typed facts only (conversion/equality
// probe outcomes, type flags, import outcome,
// finite probes, lengths); original text never
// crosses IPC and is refilled locally. LLM evaluation
// is a cold path (one user-triggered score
// record or a golden-regression batch, not the
// approval decision / RBAC / credential surface;
// evaluation aggregate/metrics/agreement/report
// judgement already lives in its own cores); a
// core outage fails closed and no score verdict
// is fabricated.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/evaluation/llm_eval.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// LLM evaluation validation has ONE authority; the
// Python copy is deleted. Quirks preserved: head
// order metric conversion -> whitelist -> output
// type -> reference gate -> opik import gate ->
// regex gate; score computation failure is
// wrapped while metric construction and float
// conversion failures replay raw; the finite gate
// is judged before the result name fallback.
// Narrowing registered: the Opik heuristic metric
// computation (mature delegation, track/analytics
// disabled), ledger storage, timestamps, and the
// evaluation summary Space-scoped SQL read stay Python
// data plane; only score/record validation
// judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: record judgement travels under the
// record's own Space envelope (empty space under
// global_legacy so this core judges the
// rejection); a bare score_local call has no Space
// of its own and travels under global_legacy; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LlmEvalCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LlmEvalCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LlmEvalCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function verdict(
  error: string | null,
  code: string | null,
  extra: Record<string, unknown> = {},
): Record<string, unknown> {
  return { error, code, ...extra };
}

// Metric match indices mirror SUPPORTED_METRICS order:
// 0 equals, 1 contains, 2 levenshtein, 3 is_json, 4 regex.

function requireSpaceOp(params: Obj): Record<string, unknown> {
  const error = errOr(params.space_error);
  if (error) return verdict(error, null);
  if (params.space_nonempty !== true) {
    return verdict(null, "space_empty");
  }
  return verdict(null, null);
}

function validateOp(params: Obj): Record<string, unknown> {
  const metricError = errOr(params.metric_error);
  if (metricError) return verdict(metricError, null);
  const metric = params.metric_match;
  if (typeof metric !== "number" || metric < 0 || metric > 4) {
    return verdict(null, "unsupported_metric");
  }
  if (params.output_is_str !== true) {
    return verdict(null, "output_not_str");
  }
  if ((metric === 0 || metric === 1 || metric === 2)
      && params.reference_is_str !== true) {
    return verdict(null, "reference_required");
  }
  if ((metric === 0 || metric === 1 || metric === 2)
      && params.reference_empty === true) {
    // Empty-vs-empty scored 1.0 upstream; never let it record.
    return verdict(null, "reference_empty");
  }
  const importError = errOr(params.import_error);
  if (importError) return verdict(importError, null);
  if (params.import_failed === true) {
    return verdict(null, "opik_unavailable");
  }
  if (metric === 4) {
    const regexError = errOr(params.regex_error);
    if (regexError) return verdict(regexError, null);
    if (params.regex_present !== true) {
      return verdict(null, "regex_required");
    }
  }
  return verdict(null, null, { metric_match: metric });
}

function finalizeOp(params: Obj): Record<string, unknown> {
  if (params.score_failed === true) {
    return verdict(null, "score_failed");
  }
  const valueError = errOr(params.value_error);
  if (valueError) return verdict(valueError, null);
  if (params.value_is_nan === true || params.value_is_inf === true) {
    return verdict(null, "value_not_finite");
  }
  if (params.value_out_of_range === true) {
    return verdict(null, "value_out_of_range");
  }
  const nameError = errOr(params.name_error);
  if (nameError) return verdict(nameError, null);
  const reasonError = errOr(params.reason_error);
  if (reasonError) return verdict(reasonError, null);
  return verdict(null, null, {
    use_name: params.name_present === true,
  });
}

function recordFieldsOp(params: Obj): Record<string, unknown> {
  const cuts: number[] = [];
  for (const field of ["dataset", "model", "actor"]) {
    const error = errOr(params[`${field}_error`]);
    if (error) return verdict(error, null);
    const length = typeof params[`${field}_length`] === "number"
      ? (params[`${field}_length`] as number) : 0;
    cuts.push(Math.min(Math.max(length, 0), 128));
  }
  return verdict(null, null, { cuts });
}

// --- dispatch -------------------------------------------------------

export interface LlmEvalRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchLlmEval(
  request: LlmEvalRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.llm_eval_space_id);
  switch (request.method) {
    case "validate":
      return validateOp(params);
    case "finalize":
      return finalizeOp(params);
    case "require_space":
      return requireSpaceOp(params);
    case "record_fields":
      return recordFieldsOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown llm evaluation method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LlmEvalRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLlmEval(request),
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
