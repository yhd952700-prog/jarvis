// Office doc-comments judgement core: the
// deterministic verdicts behind
// src/office/doc_comments.py -- DocCommentStore
// add/get/list/resolve/delete input gates (Space
// gate, doc/author/body/quote/resolved_by text
// gates with their per-field limits, anchor
// object/page/offset/order/quote gates, parent
// check selection and missing-parent refusal,
// include-resolved selection, row-present and
// rowcount outcome gates). The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads
// nothing -- Python keeps the probes and the
// SQLite execution as the data plane, staged in
// the legacy order (space, doc, author, body,
// anchor kind, page, both offset fetches, start
// offset, end offset, offset order, quote fetch
// and text, parent truthiness, parent row) and
// extracting typed facts only: probe outcomes,
// text lengths and integer-gate facts. Space,
// doc, author, body and quote text never cross
// IPC; values and error text are rendered
// locally. A core outage fails closed: no
// verdict is fabricated either way. Cold path
// only: the office API doc-comments endpoints,
// never a render or request loop.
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
// judgement): the rules are JARVIS's own office
// doc-comment guard, moved here verbatim.
// Quirks preserved: text is stripped before the
// empty/length gates and the length gate never
// probes an empty text; a bool page/offset is
// refused even though bool is an int; both
// offsets are fetched before either is
// validated, start validated before end, the
// order gate runs before the quote is fetched;
// unknown anchor keys are ignored; a falsy
// parent_id skips the parent check; probe errors
// captured by the adapter raise only where
// legacy raised them, in legacy order.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: judgement travels under the
// caller's real Space envelope (an invalid Space
// claim travels under global_legacy so this core
// refuses it); a payload claiming a Space must
// claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OfficeDocCommentsCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OfficeDocCommentsCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OfficeDocCommentsCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function errorSource(params: Record<string, unknown>): string | null {
  const value = params.error_source;
  if (value === null || value === undefined) return null;
  if (typeof value !== "string" || !value) {
    return fail(
      "bad_facts",
      "office doc-comments error_source is not a string",
    );
  }
  return value;
}

function raiseVerdict(source: string): Verdict {
  return { action: "raise", source };
}

function boolFact(
  params: Record<string, unknown>,
  key: string,
): boolean | null {
  const value = params[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts",
      `office doc-comments fact ${key} is not a boolean`,
    );
  }
  return value;
}

function needBool(
  params: Record<string, unknown>,
  key: string,
): boolean {
  const value = boolFact(params, key);
  if (value === null) {
    return fail(
      "bad_facts",
      `office doc-comments fact ${key} is missing`,
    );
  }
  return value;
}

function spacePhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const kind = params.space_kind;
  if (kind === "ok") return { action: "proceed" };
  if (kind === "blank") return { action: "refuse_space" };
  return fail(
    "bad_facts",
    `office doc-comments space_kind is unknown: ${String(kind)}`,
  );
}

// Per-field text limits live here, not in the
// adapter: the adapter sends the field name and
// the stripped length only.
const TEXT_LIMITS: Record<string, number> = {
  "doc_id": 200,
  "author": 100,
  "body": 4000,
  "anchor.quote": 500,
  "resolved_by": 100,
};

function textPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  const field = params.field;
  if (typeof field !== "string" || !(field in TEXT_LIMITS)) {
    return fail(
      "bad_facts",
      `office doc-comments text field is unknown: ${String(field)}`,
    );
  }
  if (needBool(params, "empty")) {
    return { action: "refuse_text_empty" };
  }
  const length = params.length;
  if (
    typeof length !== "number"
    || !Number.isInteger(length)
    || length < 0
  ) {
    return fail(
      "bad_facts",
      "office doc-comments text length is not a count",
    );
  }
  const limit = TEXT_LIMITS[field];
  if (length > limit) {
    return { action: "refuse_text_long", limit };
  }
  return { action: "proceed" };
}

function anchorKindPhase(params: Record<string, unknown>): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (needBool(params, "is_none")) return { action: "anchor_empty" };
  return needBool(params, "is_dict")
    ? { action: "proceed" }
    : { action: "refuse_anchor_object" };
}

// One integer gate (page >= 1, offsets >= 0): a
// present value must be an int, never a bool, and
// not below the floor. The adapter probes the
// floor comparison only where legacy's or-chain
// reached it.
function intGatePhase(
  params: Record<string, unknown>,
  belowKey: string,
  refuseAction: string,
): Verdict {
  const source = errorSource(params);
  if (source !== null) return raiseVerdict(source);
  if (!needBool(params, "present")) return { action: "proceed" };
  if (!needBool(params, "is_int")) return { action: refuseAction };
  if (needBool(params, "is_bool")) return { action: refuseAction };
  return needBool(params, belowKey)
    ? { action: refuseAction }
    : { action: "proceed" };
}

function judge(params: Record<string, unknown>): Verdict {
  const phase = params.phase;
  switch (phase) {
    case "space":
      return spacePhase(params);
    case "text":
      return textPhase(params);
    case "anchor_kind":
      return anchorKindPhase(params);
    case "anchor_page":
      return intGatePhase(params, "below_min", "refuse_page");
    case "anchor_offsets_fetch": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return { action: "proceed" };
    }
    case "anchor_offset": {
      const key = params.key;
      if (key !== "start_offset" && key !== "end_offset") {
        return fail(
          "bad_facts",
          `office doc-comments offset key is unknown: ${String(key)}`,
        );
      }
      return intGatePhase(params, "below_zero", "refuse_offset");
    }
    case "anchor_order": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      if (!needBool(params, "both_present")) {
        return { action: "proceed" };
      }
      return needBool(params, "lt")
        ? { action: "refuse_offset_order" }
        : { action: "proceed" };
    }
    case "anchor_quote_fetch": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "present")
        ? { action: "quote_present" }
        : { action: "quote_absent" };
    }
    case "parent": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "truthy")
        ? { action: "check_parent" }
        : { action: "skip_parent" };
    }
    case "parent_row": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "found")
        ? { action: "proceed" }
        : { action: "refuse_parent_missing" };
    }
    case "include_resolved": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "truthy")
        ? { action: "include_all" }
        : { action: "only_open" };
    }
    case "list_doc": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return { action: "proceed" };
    }
    case "row_present": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      return needBool(params, "present")
        ? { action: "found" }
        : { action: "missing" };
    }
    case "rowcount": {
      const source = errorSource(params);
      if (source !== null) return raiseVerdict(source);
      const count = params.count;
      if (typeof count !== "number" || !Number.isInteger(count)) {
        return fail(
          "bad_facts",
          "office doc-comments rowcount is not an integer",
        );
      }
      return count > 0
        ? { action: "changed" }
        : { action: "unchanged" };
    }
    default:
      return fail(
        "bad_facts",
        `unknown office doc-comments phase: ${String(phase)}`,
      );
  }
}

export interface OfficeDocCommentsRequest {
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

export function dispatchOfficeDocComments(
  request: OfficeDocCommentsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.office_doc_comments_space_id);
  switch (request.method) {
    case "add":
    case "get":
    case "list":
    case "resolve":
    case "delete":
      return judge(params);
    default:
      return fail(
        "unknown_method",
        `unknown office doc-comments method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OfficeDocCommentsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOfficeDocComments(request),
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
