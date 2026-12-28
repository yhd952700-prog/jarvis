// Decision twin core: the decision-style / relationship
// entry judgement (add gate order -- explicit consent
// first, then the known-kind set, then non-empty entry,
// then the 500-character cap; delete by id match with
// the clear-key verdict only when the last row goes;
// clear count; summary three-kind counts with unknown
// kinds counted in the total only) as deterministic
// verdicts. This core stores nothing and reads nothing --
// Python keeps the memory-kernel ledger rows (entry ids,
// entry text, relationship content) as single truth and
// passes typed facts only: a consent-is-true boolean, a
// kind enum fact, the stripped entry length, per-row
// kind enum facts and per-row id-match booleans. Entry
// text, entry ids and relationship content never cross
// IPC; verdicts return reasons / kept row indices and
// Python renders the original messages and applies the
// row changes locally.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/ai/decision_twin.py): the rules are JARVIS's own
// judgement, moved here verbatim so decision-twin entries
// have ONE authority; the Python copy is deleted. Quirks
// preserved: consent must be exactly True (a truthy 1 or
// "yes" refuses, checked before the kind); the kind set
// is exact and case-sensitive, a non-string kind is
// unknown; the length cap is on the stripped text and
// 500 exactly passes; delete removes every id match and
// only an emptied list clears the ledger key, deleting
// nothing changes nothing; summary counts only the three
// known kinds, unknown stored kinds raise the total
// only, and an unhashable stored kind (list/dict in the
// ledger) refuses -- the Python dict-membership TypeError
// -- instead of being silently skipped. Sidecar
// unavailable fails closed in Python: add/delete/clear/
// summary raise instead of recording, deleting or
// fabricating counts.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// calls travel under the real Space envelope when bound,
// else the global_legacy bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class DecisionTwinCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "DecisionTwinCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new DecisionTwinCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const KINDS = ["decision_style", "relationship", "boundary"] as const;
const MAX_TEXT = 500;

// Kind enum fact: {kind: "text", text} for a string (or a
// str-Enum value), {kind: "unhashable"} for a list/dict
// stored kind, {kind: "other"} for anything else whose
// content never crosses IPC.
function kindText(raw: unknown): string | null {
  const fact = asObj(raw);
  if (fact.kind === "text" && typeof fact.text === "string") {
    return fact.text;
  }
  return null;
}

function addVerdict(params: Obj): Record<string, unknown> {
  if (params.consent_is_true !== true) {
    return { ok: false, reason: "consent_required" };
  }
  const kind = kindText(params.kind);
  if (kind === null || !(KINDS as readonly string[]).includes(kind)) {
    return { ok: false, reason: "unknown_kind" };
  }
  const length = params.clean_length;
  if (typeof length !== "number" || !Number.isInteger(length)
      || length < 0) {
    return fail("invalid_fact", "clean_length fact is malformed");
  }
  if (length === 0) return { ok: false, reason: "empty_text" };
  if (length > MAX_TEXT) return { ok: false, reason: "text_too_long" };
  return { ok: true, reason: null };
}

function rowsOf(params: Obj): Obj[] {
  if (!Array.isArray(params.rows)
      || params.rows.some((row) => asObj(row) !== row)) {
    return fail("invalid_fact", "rows fact is malformed");
  }
  return params.rows as Obj[];
}

function deleteVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const kept: number[] = [];
  rows.forEach((row, index) => {
    if (row.id_matches !== true) kept.push(index);
  });
  const deleted = kept.length !== rows.length;
  return {
    deleted,
    kept_indices: kept,
    clear_key: deleted && kept.length === 0,
  };
}

function clearVerdict(params: Obj): Record<string, unknown> {
  const count = params.row_count;
  if (typeof count !== "number" || !Number.isInteger(count)
      || count < 0) {
    return fail("invalid_fact", "row_count fact is malformed");
  }
  return { count, clear_key: count > 0 };
}

function summaryVerdict(params: Obj): Record<string, unknown> {
  const rows = rowsOf(params);
  const counts: Record<string, number> = {
    decision_style: 0,
    relationship: 0,
    boundary: 0,
  };
  for (const row of rows) {
    if (asObj(row.kind).kind === "unhashable") {
      fail("unhashable_kind", "unhashable stored kind");
    }
    const kind = kindText(row.kind);
    if (kind !== null && (KINDS as readonly string[]).includes(kind)) counts[kind] += 1;
  }
  return { total: rows.length, counts, consent_required: true };
}

export interface DecisionTwinRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  if (typeof claimed !== "string") {
    fail("space_mismatch", "payload space claim is malformed");
  }
  const space = claimed.trim();
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchDecisionTwin(
  request: DecisionTwinRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  if (envelopeSpace.length > 128 || /\s/.test(envelopeSpace)) {
    fail("space_missing", "space_id is malformed");
  }
  const params = asObj(request.params);
  const allowed: Record<string, string[]> = {
    add: ["consent_is_true", "kind", "clean_length"],
    delete: ["rows"],
    clear: ["row_count"],
    summary: ["rows"],
  };
  // twin-check-c: prototype names (constructor/toString)
  // resolved through Object.prototype and crashed on
  // keys.includes instead of refusing unknown_method.
  const keys = Object.prototype.hasOwnProperty.call(
    allowed, request.method) ? allowed[request.method] : undefined;
  if (keys && Object.keys(params).some((key) =>
      !keys.includes(key) && key !== "space_id"
      && key !== "decision_twin_space_id")) {
    fail("invalid_fact", "unknown decision twin fact");
  }
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.decision_twin_space_id);
  switch (request.method) {
    case "add":
      return addVerdict(params);
    case "delete":
      return deleteVerdict(params);
    case "clear":
      return clearVerdict(params);
    case "summary":
      return summaryVerdict(params);
    default:
      return fail(
        "unknown_method",
        "unknown decision twin method",
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as DecisionTwinRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchDecisionTwin(request),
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
