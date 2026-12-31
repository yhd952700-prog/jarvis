// Contract expiry core: the contract-expiry ledger
// judgement (register validation order space -> title
// -> expiry date -> lead days, title/counterparty
// truncation plan; get/list Space isolation with
// expiry ordering; due window days_left <= lead_days
// with days_left ordering; patrol poll due /
// notify-once-per-expiry decision; renew validation
// order space -> date -> existence) as a deterministic
// unit plan. This core stores nothing and reads
// nothing -- Python keeps the ledger rows, titles,
// counterparties, contract ids, Space values and date
// text as single truth and passes typed facts only:
// presence/match booleans, date ordinals, lead-day
// integers (clamped to a range that preserves every
// comparison against a date-ordinal difference), row
// indices and expiry sort ranks. Title, counterparty,
// id, Space and date text never cross IPC; Python
// refills them locally by index and re-raises the
// exact local exception when this core surfaces a
// recorded extraction error in judgement order.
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
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/ai/contract_expiry.py): the rules are JARVIS's
// own judgement, moved here verbatim so contract
// expiry has ONE authority; the Python copy is
// deleted. Quirks preserved: validation/error order
// per op matches the former code exactly (including
// which malformed ledger row surfaces first, and that
// due/poll only parse expiry / coerce lead for
// eligible rows); expired contracts stay due with
// negative days_left; poll counts a contract due
// before the notify-once check, so an already-notified
// contract still counts as due; list ordering is by
// raw expiry text via the extraction sort rank.
// Sidecar unavailable fails closed in Python: no
// due/notify verdict is fabricated (the patrol caller
// already treats a poll failure as best-effort).
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: ledger ops travel under the request's real
// Space envelope (stripped); the patrol poll, which
// scans every Space, travels under the global_legacy
// envelope. The signed envelope Space must match the
// params Space (enforced in server.ts), and a payload
// claiming a Space must claim the envelope Space.
// Per-row Space comparison is a typed extraction
// outcome computed in Python, so row Space values
// never cross IPC either.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class ContractExpiryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ContractExpiryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new ContractExpiryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(asObj) : [];
}

function num(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) ? value : 0;
}

function requireSpace(params: Obj): void {
  if (params.space_present !== true) {
    fail("space_missing", "space_id is required");
  }
}

interface RowFacts {
  index: number;
  rowError: boolean;
  spaceMatch: boolean;
  idMatch: boolean;
  statusActive: boolean;
  expiryValid: boolean;
  expiryOrdinal: number;
  expiryRank: number;
  leadState: string;
  lead: number;
  notifiedMatches: boolean;
}

function rows(params: Obj): RowFacts[] {
  return asList(params.rows).map((row, index) => ({
    index,
    rowError: row.row_error === true,
    spaceMatch: row.space_match === true,
    idMatch: row.id_match === true,
    statusActive: row.status_active === true,
    expiryValid: row.expiry_valid === true,
    expiryOrdinal: num(row.expiry_ordinal),
    expiryRank: num(row.expiry_rank),
    leadState: typeof row.lead_state === "string" ? row.lead_state : "ok",
    lead: num(row.lead),
    notifiedMatches: row.notified_matches === true,
  }));
}

function registerVerdict(params: Obj): Record<string, unknown> {
  requireSpace(params);
  if (params.title_present !== true) {
    fail("title_empty", "contract title is required");
  }
  if (params.date_valid !== true) {
    fail("date_invalid", "expiry date is invalid");
  }
  if (params.lead_state !== "ok") {
    fail("lead_error", "lead_days is not an integer", {
      lead_state: String(params.lead_state ?? ""),
    });
  }
  const lead = num(params.lead);
  if (lead < 0) fail("lead_negative", "lead_days must not be negative");
  return {
    state: "ok",
    lead,
    title_max: 200,
    counterparty_max: 200,
  };
}

function findIndex(params: Obj): number {
  for (const row of rows(params)) {
    if (row.rowError) {
      fail("row_error", `ledger row is malformed (row ${row.index})`, {
        index: row.index,
      });
    }
    if (row.idMatch && row.spaceMatch) return row.index;
  }
  return -1;
}

function requireRows(params: Obj): void {
  if (params.rows_error === true) {
    fail("rows_error", "ledger contracts value is not iterable");
  }
}

function getVerdict(params: Obj): Record<string, unknown> {
  requireSpace(params);
  requireRows(params);
  const index = findIndex(params);
  return { state: "ok", index: index >= 0 ? index : null };
}

function listVerdict(params: Obj): Record<string, unknown> {
  requireSpace(params);
  requireRows(params);
  const matched: RowFacts[] = [];
  for (const row of rows(params)) {
    if (row.rowError) {
      fail("row_error", `ledger row is malformed (row ${row.index})`, {
        index: row.index,
      });
    }
    if (row.spaceMatch) matched.push(row);
  }
  if (params.list_error) {
    fail("list_error", "ledger rows cannot be ordered", {
      list_error: String(params.list_error),
    });
  }
  matched.sort((a, b) => a.expiryRank - b.expiryRank);
  return { state: "ok", indices: matched.map((row) => row.index) };
}

function dueVerdict(params: Obj): Record<string, unknown> {
  requireSpace(params);
  if (params.today_valid !== true) {
    fail("today_invalid", "today date is invalid");
  }
  requireRows(params);
  const today = num(params.today_ordinal);
  const due: { index: number; days_left: number }[] = [];
  for (const row of rows(params)) {
    if (row.rowError) {
      fail("row_error", `ledger row is malformed (row ${row.index})`, {
        index: row.index,
      });
    }
    if (!row.spaceMatch || !row.statusActive) continue;
    if (!row.expiryValid) {
      fail(
        "row_date_invalid",
        `ledger expiry date is invalid (row ${row.index})`,
        {
        index: row.index,
      });
    }
    if (row.leadState !== "ok") {
      fail(
        "row_lead_error",
        `ledger lead_days is not an integer (row ${row.index})`,
        {
        index: row.index,
        lead_state: row.leadState,
      });
    }
    const daysLeft = row.expiryOrdinal - today;
    if (daysLeft <= row.lead) {
      due.push({ index: row.index, days_left: daysLeft });
    }
  }
  due.sort((a, b) => a.days_left - b.days_left);
  return { state: "ok", rows: due };
}

function pollVerdict(params: Obj): Record<string, unknown> {
  if (params.today_valid !== true) {
    fail("today_invalid", "today date is invalid");
  }
  requireRows(params);
  const today = num(params.today_ordinal);
  const decided: {
    index: number;
    days_left: number;
    due: boolean;
    notify: boolean;
  }[] = [];
  // The former code notified row by row and a malformed
  // later row raised after earlier notifications had
  // already fired (and before the ledger save). Preserve
  // that order: return the decided prefix plus the error
  // for Python to surface after notifying the prefix.
  for (const row of rows(params)) {
    if (row.rowError) {
      return {
        state: "ok",
        rows: decided,
        error: { reason: "row_error", index: row.index },
      };
    }
    if (!row.statusActive) continue;
    if (!row.expiryValid) {
      return {
        state: "ok",
        rows: decided,
        error: { reason: "row_date_invalid", index: row.index },
      };
    }
    if (row.leadState !== "ok") {
      return {
        state: "ok",
        rows: decided,
        error: { reason: "row_lead_error", index: row.index },
      };
    }
    const daysLeft = row.expiryOrdinal - today;
    const due = daysLeft <= row.lead;
    decided.push({
      index: row.index,
      days_left: daysLeft,
      due,
      notify: due && !row.notifiedMatches,
    });
  }
  return { state: "ok", rows: decided, error: null };
}

function renewVerdict(params: Obj): Record<string, unknown> {
  requireSpace(params);
  if (params.date_valid !== true) {
    fail("date_invalid", "expiry date is invalid");
  }
  requireRows(params);
  const index = findIndex(params);
  if (index < 0) fail("not_found", "contract does not exist");
  return { state: "ok", index };
}

export interface ContractExpiryRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchContractExpiry(
  request: ContractExpiryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.contract_expiry_space_id);
  switch (request.method) {
    case "register":
      return registerVerdict(params);
    case "get":
      return getVerdict(params);
    case "list":
      return listVerdict(params);
    case "due":
      return dueVerdict(params);
    case "poll":
      return pollVerdict(params);
    case "renew":
      return renewVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown contract expiry method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ContractExpiryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchContractExpiry(request),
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
