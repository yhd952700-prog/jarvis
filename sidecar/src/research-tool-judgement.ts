// Research-tool judgement core: the deterministic
// verdicts behind WebResearchTool,
// KnowledgeSearchTool and KnowledgeIngestTool in
// src/ai/tools/builtin.py -- the web-research
// enabled gate, the report ok gate with its error
// fallback form (report error or the literal
// no-source text), and the knowledge available
// gate with its reason fallback form (payload
// reason or the literal unavailable text) for both
// knowledge tools. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python keeps
// the probes (enabled/ok/error and
// available/reason truthiness, in the old order)
// and the web/knowledge retrieval as the data
// plane, passing typed facts only (probe booleans,
// probe error sources); the query, the text, the
// title and the result content never cross, the
// error text is refilled locally from the verdict
// returned here. A probe exception is re-raised
// locally from the source this core selects in the
// old evaluation order. A core outage fails closed
// and no research-tool verdict is fabricated. Cold
// path only: one judgement per tool phase, never a
// per-row loop.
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
// judgement): the rules are JARVIS's own research
// tool contract, moved here verbatim. Quirks
// preserved: a disabled web search raises before
// any provider is consulted; a failed report
// message is the report error iff truthy else the
// literal no-source text; an unavailable knowledge
// payload message is the payload reason iff truthy
// else the literal unavailable text, for search
// and ingest alike; the error/reason probe runs
// only on the failing branch, exactly as the old
// `or` fallback evaluated it. Narrowing
// registered: non-standard operands (evil
// truthiness/attribute/item probes) keep their
// Python probes locally in the old order and this
// core selects the error source / verdict form
// for the extracted facts.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ResearchToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ResearchToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ResearchToolCoreError(reason, message, params);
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

function webEnabledOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.enabled === true
    ? { action: "proceed" }
    : { action: "disabled" };
}

function webReportOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.ok === true) return { action: "proceed" };
  return {
    action: "failed",
    msg_form: params.error_truthy === true ? "error" : "default",
  };
}

function knowledgeGateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  if (params.available === true) return { action: "proceed" };
  return {
    action: "unavailable",
    msg_form: params.reason_truthy === true ? "reason" : "default",
  };
}

export interface ResearchToolRequest {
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

export function dispatchResearchTool(
  request: ResearchToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.research_tool_space_id);
  switch (request.method) {
    case "research_tool_judgement":
      switch (params.phase) {
        case "web_enabled":
          return webEnabledOp(params);
        case "web_report":
          return webReportOp(params);
        case "knowledge_search_gate":
        case "knowledge_ingest_gate":
          return knowledgeGateOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown research tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown research tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ResearchToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchResearchTool(request) }),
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
