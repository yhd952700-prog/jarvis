// Builtin-wrapper judgement core: the
// deterministic verdicts behind the calculate /
// knowledge_search / knowledge_ingest / web_search
// wrappers in src/ai/tools/plugin_tools.py -- the
// expression/expr, query/q and text/content
// fallback selection forms, the stripped empty
// gates with their per-tool prompt messages, the
// int(top_k / max_results) conversion gates, the
// title strip-or-None form, and the result.ok
// outcome gate with per-tool failure prefixes.
// The former Python judgement is deleted; this
// core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the probes
// (truthiness, str/strip, int coercion, the
// result.ok access, in the old order, staged so
// a failing gate never probes later operands),
// the builtin tool execution and _dump as the
// data plane, passing typed facts only (probe
// booleans, numeric decimal strings, probe error
// kind/source); the expression/query/text/title
// strings never cross, and message text is
// refilled locally from the verdict returned
// here. A probe exception is re-raised locally
// from the source this core selects in the old
// evaluation order. A core outage fails closed
// and no builtin-wrapper verdict is fabricated.
// Cold path only: a few judgements per tool
// call, never a per-row loop.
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
// judgement): the rules are JARVIS's own
// builtin-wrapper tool contract, moved here
// verbatim. Quirks preserved: each fallback
// probes the primary first and the keyword only
// when the primary is falsy, then str()s and
// strips the selected body for the empty gate
// (both falsy strips the empty string); a
// stripped-empty body returns the per-tool
// prompt before the int/title probes run; the
// tool is instantiated before the str/int/title
// operand probes, in the old kwargs order;
// int(top_k / max_results) failure is uncaught
// and re-raised verbatim (no default); a
// stripped-empty title becomes None, a non-empty
// stripped title is passed stripped; result.ok
// is accessed once and selects the failure
// prefix or the _dump success form. Narrowing
// registered: non-standard operands (evil
// truthiness/str/strip/int probes, a stateful
// result.ok) keep their Python probes locally
// in the old order and this core selects the
// error source / verdict form for the extracted
// facts; coercion itself is a Python probe, the
// gate decision is here. Coerced top_k /
// max_results are exact ints, so they cross as
// decimal strings.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BuiltinWrapperCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BuiltinWrapperCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BuiltinWrapperCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function raiseSource(source: unknown): Verdict {
  return { action: "raise", source: String(source) };
}

const EMPTY_KEYS: Record<string, string> = {
  calculate: "empty_expression",
  knowledge_search: "empty_query",
  knowledge_ingest: "empty_text",
  web_search: "empty_web_query",
};

const FAILURE_KEYS: Record<string, string> = {
  calculate: "calculate_failed",
  knowledge_search: "knowledge_search_failed",
  knowledge_ingest: "knowledge_ingest_failed",
  web_search: "web_search_failed",
};

function selectGate(params: Record<string, unknown>): Verdict {
  const form =
    params.primary_truthy === true
      ? "primary"
      : params.kw_truthy === true
        ? "kw"
        : "empty";
  if (params.error_source) {
    return { ...raiseSource(params.error_source), form };
  }
  return params.stripped_nonempty === true
    ? { action: "proceed", form }
    : {
        action: "fail_empty",
        form,
        message_key: EMPTY_KEYS[String(params.tool)] ?? "empty_query",
      };
}

function callGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const verdict: Verdict = { action: "proceed" };
  if (params.value_text !== undefined) {
    verdict.value = String(params.value_text);
  }
  if (params.title_nonempty !== undefined) {
    verdict.title_form =
      params.title_nonempty === true ? "title" : "none";
  }
  return verdict;
}

function outcomeGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.ok_truthy === true
    ? { action: "dump" }
    : {
        action: "fail",
        message_key:
          FAILURE_KEYS[String(params.tool)] ?? "calculate_failed",
      };
}

export interface BuiltinWrapperRequest {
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

export function dispatchBuiltinWrapper(
  request: BuiltinWrapperRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.builtin_wrapper_space_id);
  switch (request.method) {
    case "builtin_wrapper_judgement":
      switch (params.phase) {
        case "select_gate":
          return selectGate(params);
        case "call_gate":
          return callGate(params);
        case "outcome_gate":
          return outcomeGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown builtin wrapper phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown builtin wrapper method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BuiltinWrapperRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBuiltinWrapper(request),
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
