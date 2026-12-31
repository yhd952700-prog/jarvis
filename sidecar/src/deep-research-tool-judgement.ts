// Deep-research-tool judgement core: the
// deterministic verdicts behind the deep_research
// wrapper in src/ai/tools/deep_research_tools.py --
// the question/q fallback selection form, the
// stripped-question empty gate, the
// max_rounds/max_results int conversion gates with
// their failure defaults (2 / 6), and the report
// outcome status (ok / no_sources) plus error
// inclusion gate. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the probes (truthiness, strip, int coercion, the
// three report.ok accesses, in the old order,
// staged so a failing gate never probes later
// operands), the research orchestrator run and
// report formatting as the data plane, passing
// typed facts only (probe booleans, numeric
// decimal strings, probe error kind/source); the
// question string never crosses, and error text is
// refilled locally from the verdict returned here.
// A probe exception is re-raised locally from the
// source this core selects in the old evaluation
// order. A core outage fails closed and no
// deep-research-tool verdict is fabricated. Cold
// path only: a few judgements per tool call, never
// a per-row loop.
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
// deep-research tool contract, moved here
// verbatim. Quirks preserved: the question
// fallback probes the primary first and the q
// keyword only when the primary is falsy, then
// strips the selected body (both falsy strips the
// empty string); a stripped-empty question fails
// before either int gate is probed; rounds is
// probed before limit and a non-TypeError/
// ValueError rounds probe failure never probes
// limit; int conversion failure (TypeError or
// ValueError only) takes the literal default 2
// for rounds and 6 for limit; report.ok is
// accessed three times in the old order (success
// value raw, status truthiness, error-inclusion
// truthiness) with question/as_dict/format_report
// between the second and third accesses, so a
// stateful ok can split status from error
// inclusion. Narrowing registered: non-standard
// operands (evil truthiness/strip/int probes, a
// stateful report.ok) keep their Python probes
// locally in the old order and this core selects
// the error source / verdict form for the
// extracted facts; coercion itself is a Python
// probe, the gate decision is here. Coerced
// rounds/limit are exact ints, so they cross as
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

export class DeepResearchToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DeepResearchToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DeepResearchToolCoreError(reason, message, params);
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

function probeError(
  params: Record<string, unknown>,
  failValue: string,
): Verdict | null {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.error_kind === "raise") {
    return raiseSource(params.error_probe ?? "probe");
  }
  if (params.error_kind === "fail") {
    return { action: "proceed", value: failValue };
  }
  return null;
}

function questionGate(params: Record<string, unknown>): Verdict {
  const q_form =
    params.question_truthy === true
      ? "question"
      : params.kw_truthy === true
        ? "kw"
        : "empty";
  if (params.error_source) {
    return { ...raiseSource(params.error_source), q_form };
  }
  return params.stripped_nonempty === true
    ? { action: "proceed", q_form }
    : { action: "fail_empty", q_form };
}

function roundsGate(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "2");
  if (err) return err;
  return { action: "proceed", value: String(params.value_text ?? "") };
}

function limitGate(params: Record<string, unknown>): Verdict {
  const err = probeError(params, "6");
  if (err) return err;
  return { action: "proceed", value: String(params.value_text ?? "") };
}

function outcomeGate(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return {
    action: "proceed",
    status: params.status_ok === true ? "ok" : "no_sources",
    include_error: params.final_ok !== true,
  };
}

export interface DeepResearchToolRequest {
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

export function dispatchDeepResearchTool(
  request: DeepResearchToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.deep_research_tool_space_id);
  switch (request.method) {
    case "deep_research_tool_judgement":
      switch (params.phase) {
        case "question_gate":
          return questionGate(params);
        case "rounds_gate":
          return roundsGate(params);
        case "limit_gate":
          return limitGate(params);
        case "outcome_gate":
          return outcomeGate(params);
        default:
          return fail(
            "bad_phase",
            `unknown deep research tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown deep research tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DeepResearchToolRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDeepResearchTool(request),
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
