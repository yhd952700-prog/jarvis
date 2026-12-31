// Datetime-tool judgement core: the deterministic
// verdicts behind DateTimeTool._execute in
// src/ai/tools/builtin.py -- the operation dispatch
// order (now, format, add_days, diff, parse, else
// unknown), the missing-date use-now decision for
// format/add_days, the diff/parse required-date gates
// with their error selection, and the diff direction
// decision. The former Python judgement is deleted;
// this core is the ONE authority. It stores nothing
// and reads nothing -- Python keeps the probes
// (operation equality, date presence) and the date
// parsing/formatting execution as the data plane,
// passing typed facts only (equality booleans,
// presence booleans, diff-days value, probe error
// sources); the operation and date text never cross,
// the error and direction text is refilled locally
// from the verdict returned here. A probe exception
// is re-raised locally from the source this core
// selects in the old evaluation order. A core outage
// fails closed and no datetime verdict is fabricated.
// Cold path only: one judgement per tool call, never
// a per-row or per-request loop.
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
// judgement): the rules are JARVIS's own datetime
// tool contract, moved here verbatim. Quirks
// preserved: operation matching is exact and
// case-sensitive in the old elif order, so "NOW"
// is unknown; format/add_days with a falsy
// date_str use now instead of erroring, while
// diff requires both dates and parse requires
// date_str, each with its own error text; the
// diff direction reads diff.days only, so a
// same-day time difference (days 0, seconds
// positive) still reports the dates as the same,
// and a negative partial day floors to days -1
// and reports date2 before date1. Narrowing
// registered: non-standard operands (evil
// operation equality / date presence probes) keep
// their Python probes locally in the old order
// and this core selects the error source /
// verdict for the extracted facts; equality
// probing stops at the first match exactly as
// the old elif chain did, and the diff presence
// probe of date_str2 only runs when date_str is
// present exactly as the old short-circuit did.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (tool operation rules
// are owner-global and no Space data crosses);
// a payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DatetimeToolCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DatetimeToolCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DatetimeToolCoreError(reason, message, params);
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

const OPERATIONS = ["now", "format", "add_days", "diff", "parse"];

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
  const datePresent = params.date_present === true;
  switch (operation) {
    case "format":
    case "add_days":
      return { action: datePresent ? "parse_date" : "use_now" };
    case "diff":
      return datePresent && params.date2_present === true
        ? { action: "proceed" }
        : { action: "diff_required" };
    case "parse":
      return datePresent
        ? { action: "proceed" }
        : { action: "parse_required" };
    default:
      return fail(
        "bad_gate_operation",
        `unknown datetime gate operation: ${operation}`,
      );
  }
}

function directionOp(params: Record<string, unknown>): Verdict {
  const days = Number(params.diff_days);
  if (days > 0) return { action: "after" };
  if (days < 0) return { action: "before" };
  return { action: "same" };
}

export interface DatetimeToolRequest {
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

export function dispatchDatetimeTool(
  request: DatetimeToolRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.datetime_tool_space_id);
  switch (request.method) {
    case "datetime_tool_judgement":
      switch (params.phase) {
        case "dispatch":
          return dispatchOp(params);
        case "gate":
          return gateOp(params);
        case "direction":
          return directionOp(params);
        default:
          return fail(
            "bad_phase",
            `unknown datetime tool phase: ${String(params.phase)}`,
          );
      }
    default:
      return fail(
        "unknown_method",
        `unknown datetime tool method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DatetimeToolRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchDatetimeTool(request) }),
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
