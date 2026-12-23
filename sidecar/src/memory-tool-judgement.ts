// Memory-tool judgement core: the deterministic
// verdicts behind MemoryTool._execute in
// src/ai/tools/builtin.py -- the operation dispatch
// order (add, get, search, list, remove, clear, else
// unknown), the per-operation required-field gates
// with their error selection, the get found verdict,
// and the priority value/str form decision. The
// former Python judgement is deleted; this core is
// the ONE authority. It stores nothing and reads
// nothing -- Python keeps the probes (operation
// equality, required-field presence, item presence,
// priority attribute presence) and the working-memory
// execution as the data plane, passing typed facts
// only (equality booleans, presence booleans, probe
// error sources); the operation and content/item/
// query text never cross, the error text is refilled
// locally from the verdict returned here. A probe
// exception is re-raised locally from the source
// this core selects in the old evaluation order. A
// core outage fails closed and no memory verdict is
// fabricated. Cold path only: one judgement per tool
// call, never a per-row or per-request loop.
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
// judgement): the rules are JARVIS's own memory
// tool contract, moved here verbatim. Quirks
// preserved: operation matching is exact and
// case-sensitive in the old elif order, so "ADD"
// is unknown; add requires content, get/remove
// require item_id and search requires query, each
// with its own error text, while list/clear are
// ungated; a get whose item is None reports
// found false instead of erroring; the priority
// renders through its .value attribute when one
// is present and through str() otherwise.
// Narrowing registered: non-standard operands
// (evil operation equality / required-field
// presence / priority probes) keep their Python
// probes locally in the old order and this core
// selects the error source / verdict for the
// extracted facts; equality probing stops at the
// first match exactly as the old elif chain did,
// and only the dispatched operation's required
// field is presence-probed exactly as the old
// branch did.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MemoryToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MemoryToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MemoryToolCoreError(reason, message, params);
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

const OPERATIONS = ["add", "get", "search", "list", "remove", "clear"];

function dispatchOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const eq = Array.isArray(params.eq) ? params.eq : [];
  for (let i = 0; i < OPERATIONS.length; i += 1) {
    if (eq[i] === true) return { action: OPERATIONS[i] };
  }
  return { action: "unknown" };
}

function gateOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  const operation = String(params.operation);
  const present = params.present === true;
  switch (operation) {
    case "add":
      return present
        ? { action: "proceed" }
        : { action: "content_required" };
    case "get":
    case "remove":
      return present
        ? { action: "proceed" }
        : { action: "item_id_required" };
    case "search":
      return present
        ? { action: "proceed" }
        : { action: "query_required" };
    case "list":
    case "clear":
      return { action: "proceed" };
    default:
      return fail(
        "bad_gate_operation",
        `unknown memory gate operation: ${operation}`,
      );
  }
}

function foundOp(params: Record<string, unknown>): Verdict {
  return params.item_present === true
    ? { action: "found" }
    : { action: "not_found" };
}

function priorityOp(params: Record<string, unknown>): Verdict {
  if (params.error_source) return raiseSource(params.error_source);
  return params.has_value === true
    ? { action: "value" }
    : { action: "str" };
}

export interface MemoryToolRequest {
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

export function dispatchMemoryTool(
  request: MemoryToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.memory_tool_space_id);
  switch (request.method) {
    case "memory_tool_judgement":
      switch (params.phase) {
        case "dispatch":
          return dispatchOp(params);
        case "gate":
          return gateOp(params);
        case "found":
          return foundOp(params);
        case "priority":
          return priorityOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown memory tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown memory tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MemoryToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchMemoryTool(request) }),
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
