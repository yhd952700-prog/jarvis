// Event JSON-safe judgement core: the deterministic
// verdicts behind the gateway event summary surface
// (_json_safe / _event_summary_text in
// src/gateway/events.py, production caller
// _summarize for GET /v1/events and
// GET /v1/events/stream) -- which representation
// branch a payload node takes (identity, datetime
// isoformat, dict rebuild, sequence rebuild, JSON-
// serializable identity, repr fallback) and which
// summary-text branch an event payload takes
// (first-three dict parts, raw string, empty for
// None, repr of the JSON-safe form). The former
// Python judgement in src/gateway/events.py is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// probes in the old order (is-None, scalar/datetime
// isinstance, dict isinstance, list/tuple/set
// isinstance, json.dumps attempt; summary: dict
// isinstance + truthiness, str isinstance +
// truthiness, is-None) and extracts typed boolean
// facts only. Event payloads, keys and values
// never cross IPC; they stay Python data-plane
// values, refilled locally per this verdict. A
// core outage fails closed: no representation
// verdict is fabricated.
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
// Python probe execution stays Python; only typed
// facts enter IPC. Quirks preserved: None and the
// scalar tuple short-circuit before any container
// probe, datetime inside that tuple still renders
// via isoformat, dict keys are stringified locally
// on rebuild, tuple/set rebuild as lists, a node
// json.dumps accepts passes through by identity
// while TypeError/ValueError falls back to repr,
// and the summary text joins only the first three
// dict entries while an empty string / empty dict
// / falsy non-None payload takes the repr branch
// (only None is empty). Unknown methods, phases,
// inconsistent phases and non-boolean facts are
// refused, never faked as a branch.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: event summaries span Spaces, so calls
// travel under the global_legacy envelope; a
// payload claiming a Space must claim the envelope
// Space. The event's own space id never crosses
// IPC.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class EventJsonSafeCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "EventJsonSafeCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new EventJsonSafeCoreError(reason, message, params);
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
    `event json safe fact ${fact} is not valid`);
}

function boolFact(
  params: Record<string, unknown>,
  fact: string,
  expected?: boolean,
): boolean {
  const value = params[fact];
  if (typeof value !== "boolean") return badFacts(fact);
  if (expected !== undefined && value !== expected) {
    return badFacts(fact);
  }
  return value;
}

function judgeNode(params: Record<string, unknown>): Verdict {
  if (params.phase === "none") {
    boolFact(params, "is_none", true);
    return { outcome: "identity" };
  }
  if (params.phase === "scalar") {
    boolFact(params, "is_none", false);
    boolFact(params, "is_scalar", true);
    const isDatetime = boolFact(params, "is_datetime");
    return { outcome: isDatetime ? "isoformat" : "identity" };
  }
  if (params.phase === "dict") {
    boolFact(params, "is_none", false);
    boolFact(params, "is_scalar", false);
    boolFact(params, "is_dict", true);
    return { outcome: "dict" };
  }
  if (params.phase === "seq") {
    boolFact(params, "is_none", false);
    boolFact(params, "is_scalar", false);
    boolFact(params, "is_dict", false);
    boolFact(params, "is_seq", true);
    return { outcome: "seq" };
  }
  if (params.phase === "dumps") {
    boolFact(params, "is_none", false);
    boolFact(params, "is_scalar", false);
    boolFact(params, "is_dict", false);
    boolFact(params, "is_seq", false);
    const dumpsOk = boolFact(params, "dumps_ok");
    return { outcome: dumpsOk ? "identity" : "repr" };
  }
  return fail(
    "unknown_phase",
    `unknown event json safe node phase: ${String(params.phase)}`);
}

function judgeSummary(params: Record<string, unknown>): Verdict {
  if (params.phase === "parts") {
    boolFact(params, "is_dict", true);
    boolFact(params, "dict_truthy", true);
    return { outcome: "parts" };
  }
  if (params.phase === "text") {
    const isDict = boolFact(params, "is_dict");
    if (isDict) boolFact(params, "dict_truthy", false);
    boolFact(params, "is_str", true);
    boolFact(params, "str_truthy", true);
    return { outcome: "text" };
  }
  if (params.phase === "fallback") {
    const isDict = boolFact(params, "is_dict");
    if (isDict) boolFact(params, "dict_truthy", false);
    const isStr = boolFact(params, "is_str");
    if (isStr) boolFact(params, "str_truthy", false);
    const isNone = boolFact(params, "is_none");
    return { outcome: isNone ? "empty" : "repr" };
  }
  return fail(
    "unknown_phase",
    `unknown event json safe summary phase: ${String(params.phase)}`);
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method === "node") return judgeNode(params);
  if (method === "summary") return judgeSummary(params);
  return fail(
    "unknown_method",
    `unknown event json safe method: ${method}`);
}

export interface EventJsonSafeRequest {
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

export function dispatchEventJsonSafe(
  request: EventJsonSafeRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.event_json_safe_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as EventJsonSafeRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchEventJsonSafe(request),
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
