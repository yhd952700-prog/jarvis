// Support ticket judgement core: create validation (empty
// subject refusal, field caps, default category, initial
// status), list judgement (status filter validation, filter,
// created_at descending order) and the status transition
// table (open -> in_progress/closed, in_progress -> closed,
// closed terminal; unknown status refused before any ticket
// lookup) as deterministic verdicts. This core stores nothing
// and reads nothing -- Python keeps the JSON store, ticket
// ids, timestamps and history assembly as single truth, and
// passes typed facts only: subject/category empty booleans,
// status enum values and Python-assigned created_at
// string-sort ranks. Subject, body, category and reporter
// texts, ticket ids and file paths never cross IPC;
// user-facing messages are refilled locally in Python from
// the verdict kind.
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT",
// covered by the repository root LICENSE (MIT); no upstream
// root NOTICE, and no enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over
// from the deleted Python judgement in
// src/support/tickets.py):
// - The ticket rules are JARVIS's own judgement, moved here
//   verbatim so the verdict has ONE authority; the Python
//   copy is deleted. Quirks preserved: an unknown new status
//   is refused before the ticket is looked up, an unknown
//   stored current status allows no transition, list ties on
//   created_at keep store order, and a missing/empty stored
//   status reads as "open" (Python-side fact extraction).
// - Space guard layer + JSON dispatch are the JARVIS seam:
//   the signed envelope Space must match the params Space
//   (enforced in server.ts), and a payload claiming a Space
//   must claim the envelope Space. Calls travel under the
//   global_legacy bucket, which grants nothing (the ticket
//   store is global, owner-gated at the HTTP face). Sidecar
//   unavailable fails closed in Python: the call raises and
//   no ticket verdict is fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class SupportTicketCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SupportTicketCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SupportTicketCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

const STATUSES = ["open", "in_progress", "closed"];

const TRANSITIONS: Record<string, string[]> = {
  open: ["in_progress", "closed"],
  in_progress: ["closed"],
  closed: [],
};

function create(params: Obj): Record<string, unknown> {
  if (params.subject_empty === true) {
    return { valid: false, kind: "subject_empty" };
  }
  return {
    valid: true,
    subject_cap: 200,
    body_cap: 8000,
    category_cap: 64,
    use_default_category: params.category_empty === true,
    default_category: "feedback",
    initial_status: "open",
  };
}

function checkStatus(params: Obj): Record<string, unknown> {
  const status = params.status;
  if (typeof status !== "string" || !STATUSES.includes(status)) {
    return { valid: false, kind: "unknown_status" };
  }
  return { valid: true, status };
}

function list(params: Obj): Record<string, unknown> {
  const hasFilter = params.has_filter === true;
  const filter = params.status;
  if (hasFilter &&
      (typeof filter !== "string" || !STATUSES.includes(filter))) {
    return { valid: false, kind: "unknown_status" };
  }
  const items = (Array.isArray(params.items) ? params.items : [])
    .map(asObj)
    .map((item, index) => ({
      index,
      status: typeof item.status === "string" ? item.status : null,
      rank: typeof item.created_rank === "number" &&
          Number.isFinite(item.created_rank)
        ? item.created_rank
        : 0,
    }))
    .filter((item) => !hasFilter || item.status === filter)
    .sort((a, b) => b.rank - a.rank || a.index - b.index);
  return { valid: true, order: items.map((item) => item.index) };
}

function transition(params: Obj): Record<string, unknown> {
  const next = params.new_status;
  if (typeof next !== "string" || !STATUSES.includes(next)) {
    return { valid: false, kind: "unknown_status" };
  }
  const current = typeof params.current === "string" ? params.current : "";
  const allowed = TRANSITIONS[current] ?? [];
  if (!allowed.includes(next)) {
    return { valid: false, kind: "invalid_transition" };
  }
  return { valid: true, status: next, set_closed: next === "closed" };
}

export interface SupportTicketRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return;
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchSupportTicket(
  request: SupportTicketRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.support_ticket_space_id);
  switch (request.method) {
    case "create":
      return create(params);
    case "check_status":
      return checkStatus(params);
    case "list":
      return list(params);
    case "transition":
      return transition(params);
    default:
      return fail(
        "unknown_method",
        `unknown support ticket method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SupportTicketRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSupportTicket(request),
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
