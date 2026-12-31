// Csv-guard judgement core: the deterministic
// verdict behind csv_safe_cell in
// src/common/csv_guard.py -- text whose leading
// character is one of = + - @ \t \r would run as
// a formula in Excel/Sheets, so export prefixes
// a single quote; everything else (safe text,
// empty text, non-text values) passes through
// unchanged. The former Python judgement is
// deleted; this core is the ONE authority. It
// stores nothing and reads nothing -- Python
// keeps the probes (isinstance kind, then the
// value[:1] slice probe, in the old order) as
// the data plane, passing typed facts only
// (value kind, leading code point or null, probe
// error source); cell text itself never crosses
// IPC. A probe exception is re-raised locally
// from the source this core selects, and the
// quote concatenation stays local. A core outage
// fails closed: no csv-guard verdict is
// fabricated and no cell is exported on a
// fabricated passthrough. Cold path only:
// human-triggered CSV export, never a render
// loop.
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
// judgement): the rule is JARVIS's own CSV
// export contract, moved here verbatim. Quirks
// preserved: only the FIRST character decides
// (a leading space is safe and is not trimmed);
// the tab/CR prefixes are dangerous although
// they are whitespace; non-text values pass
// through by identity; empty text passes
// through. Narrowing registered: evil slice /
// equality probes on the leading character keep
// their Python slice probe locally in the old
// order, but the underlying leading code point
// decides here -- a sliced head whose __eq__
// lies about matching a dangerous prefix is not
// reproduced; the quote concatenation itself
// stays local, so str-subclass concatenation
// behaviour is preserved.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// global_legacy envelope (CSV export rules are
// owner-global and no Space data crosses); a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CsvGuardCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CsvGuardCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CsvGuardCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

// Leading code points that make a spreadsheet
// treat the cell as a formula: = + - @ \t \r.
const DANGEROUS_HEAD_CODES = new Set([61, 43, 45, 64, 9, 13]);

function csvGuard(params: Record<string, unknown>): Verdict {
  if (params.error_source) {
    return { action: "raise", source: String(params.error_source) };
  }
  if (params.value_kind === "other") {
    return { action: "passthrough" };
  }
  if (params.value_kind !== "str") {
    return fail(
      "bad_facts",
      `unknown csv guard value kind: ${String(params.value_kind)}`,
    );
  }
  const head = params.head_code;
  if (head === null || head === undefined) {
    return { action: "passthrough" };
  }
  if (
    typeof head !== "number" ||
    !Number.isInteger(head) ||
    head < 0 ||
    head > 0x10ffff
  ) {
    return fail("bad_facts", "csv guard head_code is not a code point");
  }
  return DANGEROUS_HEAD_CODES.has(head)
    ? { action: "prefix_quote" }
    : { action: "passthrough" };
}

export interface CsvGuardRequest {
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

export function dispatchCsvGuard(
  request: CsvGuardRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.csv_guard_space_id);
  switch (request.method) {
    case "csv_guard_judgement":
      return csvGuard(params);
    default:
      return fail(
        "unknown_method",
        `unknown csv guard method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CsvGuardRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCsvGuard(request),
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
