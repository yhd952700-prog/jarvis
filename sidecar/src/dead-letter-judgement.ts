// Dead-letter hook judgement core: the
// deterministic verdicts behind
// src/common/dead_letter.py -- the callable gate
// (a non-callable hook is refused with the legacy
// ValueError text), the hook-table probe and the
// append plan, in old short-circuit order (a
// non-callable hook never probes the table). The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes staged in the
// old order, extracting typed facts only: the
// callable boolean and probe error sources. The
// hook object, table contents and exception text
// never cross IPC and are refilled locally; the
// append execution stays Python probe/executor
// work (its return value is discarded, legacy).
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
// Python probes and the append execution stay
// Python; only their typed facts enter IPC.
// Quirks preserved: gates run in hook, table,
// append order; a probe error at any stage is
// re-raised locally with its original type, text
// and args; any table shape is accepted at the
// table stage (a missing append fails at the
// append stage, as legacy).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: dead-letter calls carry no Space of their
// own and travel under the global_legacy
// envelope; a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DeadLetterCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DeadLetterCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DeadLetterCoreError(reason, message, params);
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
      "bad_facts", "dead_letter error_source is not a name");
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function judgeHook(
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  const isCallable = params.is_callable;
  if (typeof isCallable !== "boolean") {
    return fail(
      "bad_facts", "dead_letter is_callable is not boolean");
  }
  if (!isCallable) {
    return { action: "raise_not_callable" };
  }
  return { action: "continue" };
}

function judgeProbeStage(
  phase: string,
  params: Record<string, unknown>,
): Verdict {
  const source = errorSource(params);
  if (source) return raiseVerdict(source);
  if (phase === "append") {
    return { action: "registered" };
  }
  return { action: "continue" };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "dead_letter") {
    return fail(
      "unknown_method",
      `unknown dead_letter method: ${method}`);
  }
  switch (params.phase) {
    case "hook":
      return judgeHook(params);
    case "table":
    case "append":
      return judgeProbeStage(params.phase, params);
    default:
      return fail(
        "unknown_phase",
        `unknown dead_letter phase: ${String(params.phase)}`);
  }
}

export interface DeadLetterRequest {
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

export function dispatchDeadLetter(
  request: DeadLetterRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.dead_letter_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DeadLetterRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDeadLetter(request),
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
