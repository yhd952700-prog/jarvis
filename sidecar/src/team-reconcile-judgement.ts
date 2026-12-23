// Team reconcile judgement core: the deterministic
// verdicts behind src/ai/team_reconcile.py
// reconcile_team_tasks -- per-record classification
// (missing / conflict / matched / manual_override /
// mismatched with diff fields in legacy order),
// orphans, counts, zero_diff, sample caps, apply
// target selection (missing then mismatched, via
// the last record index for a duplicated id) and
// apply failure capping. The former Python
// judgement is deleted; this core is the ONE
// authority. It stores nothing and reads nothing
// -- Python keeps the probes staged per phase
// (store list, ledger paging, per-record row /
// other / diff equality probes, human_hold only
// where diff fields are non-empty, local apply in
// target order, sample_limit int conversion after
// apply) and extracts typed facts only: record /
// ledger indices, presence and equality booleans,
// human_hold truthiness, orphan sort ranks and
// apply success booleans. Task ids, titles,
// statuses, assignees, Space ids and artifacts
// never cross IPC and are refilled locally by
// index. A core outage fails closed: no reconcile
// verdict is fabricated (the legacy safe /
// drop-gate wrappers keep catching as before).
// Cold path only: team-service startup reconcile
// and the legacy-table drop gate.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-
// level licence: packages/shared/package.json
// declares "license": "MIT", covered by the
// repository root LICENSE (MIT); no enterprise/
// ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json. Upstream
// source was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python
// judgement): the rules are JARVIS's own
// reconcile contract, moved here verbatim.
// Quirks preserved: an empty A-side Space never
// diffs, human_hold only rescues a record with
// diff fields, manual_override does not block
// zero_diff, orphans are ledger rows absent from
// the store sorted by task id (rank fact), apply
// targets resolve a duplicated id to its last
// record, the sample cap clamps at zero and caps
// failures and every sample list, apply failures
// never stop later targets. The diff phase runs
// per record so human_hold is probed only where
// diff fields are non-empty, in the legacy loop
// order with legacy exception precedence;
// equality / truthiness of exotic objects is
// probed locally exactly as legacy, only the
// resulting booleans cross.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: the reconcile is owner-global and
// travels under the global_legacy envelope; a
// payload claiming a Space must claim the
// envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TeamReconcileCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TeamReconcileCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TeamReconcileCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail("bad_facts", `team reconcile fact ${key} is not boolean`);
  }
  return value;
}

function nullableBoolFact(
  fact: Record<string, unknown>, key: string,
): boolean | null {
  const value = fact[key];
  if (value === null || value === undefined) return null;
  if (typeof value !== "boolean") {
    return fail("bad_facts", `team reconcile fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)) {
    return fail("bad_facts", `team reconcile fact ${key} is not an integer`);
  }
  return value;
}

interface RecordFact {
  rowPresent: boolean;
  otherPresent: boolean | null;
  fields: string[] | null;
  humanHold: boolean | null;
  lastIndex: number;
}

interface LedgerFact {
  inRecords: boolean;
  rank: number;
}

function recordFacts(params: Record<string, unknown>): RecordFact[] {
  const raw = params.records;
  if (!Array.isArray(raw)) {
    return fail("bad_facts", "team reconcile records is not a list");
  }
  return raw.map((entry) => {
    const fact = asObj(entry);
    const rowPresent = boolFact(fact, "row_present");
    const otherPresent = nullableBoolFact(fact, "other_present");
    const humanHold = nullableBoolFact(fact, "human_hold");
    const lastIndex = intFact(fact, "last_index");
    if (!rowPresent) {
      if (otherPresent === null) {
        return fail(
          "bad_facts", "team reconcile other_present fact is missing");
      }
      return {
        rowPresent, otherPresent, fields: null, humanHold, lastIndex,
      };
    }
    const fields: string[] = [];
    if (!boolFact(fact, "title_eq")) fields.push("title");
    if (!boolFact(fact, "status_eq")) fields.push("status");
    if (!boolFact(fact, "assignee_id_eq")) fields.push("assignee_id");
    if (!boolFact(fact, "assignee_name_eq")) fields.push("assignee_name");
    const spacePresent = boolFact(fact, "space_present");
    const spaceEq = nullableBoolFact(fact, "space_eq");
    if (spacePresent) {
      if (spaceEq === null) {
        return fail("bad_facts", "team reconcile space_eq fact is missing");
      }
      if (!spaceEq) fields.push("space_id");
    }
    if (!boolFact(fact, "artifacts_eq")) fields.push("artifacts");
    return { rowPresent, otherPresent, fields, humanHold, lastIndex };
  });
}

function ledgerFacts(params: Record<string, unknown>): LedgerFact[] {
  const raw = params.ledger;
  if (!Array.isArray(raw)) {
    return fail("bad_facts", "team reconcile ledger is not a list");
  }
  return raw.map((entry) => {
    const fact = asObj(entry);
    return {
      inRecords: boolFact(fact, "in_records"),
      rank: intFact(fact, "rank"),
    };
  });
}

interface Classification {
  matched: number;
  missing: number[];
  mismatched: { index: number; fields: string[] }[];
  conflicts: number[];
  manual: number[];
  orphans: number[];
  targets: number[];
}

function classify(
  records: RecordFact[], ledger: LedgerFact[],
): Classification {
  const out: Classification = {
    matched: 0, missing: [], mismatched: [], conflicts: [],
    manual: [], orphans: [], targets: [],
  };
  records.forEach((record, index) => {
    if (!record.rowPresent) {
      if (record.otherPresent) out.conflicts.push(index);
      else out.missing.push(index);
      return;
    }
    const fields = record.fields ?? [];
    if (fields.length === 0) {
      out.matched += 1;
    } else if (record.humanHold === null) {
      fail("bad_facts", "team reconcile human_hold fact is missing");
    } else if (record.humanHold) {
      out.manual.push(index);
    } else {
      out.mismatched.push({ index, fields });
    }
  });
  out.orphans = ledger
    .map((entry, index) => ({ entry, index }))
    .filter(({ entry }) => !entry.inRecords)
    .sort((a, b) => a.entry.rank - b.entry.rank)
    .map(({ index }) => index);
  out.targets = [
    ...out.missing.map((index) => records[index].lastIndex),
    ...out.mismatched.map(({ index }) => records[index].lastIndex),
  ];
  return out;
}

function diffPhase(params: Record<string, unknown>): Verdict {
  const records = recordFacts(params);
  ledgerFacts(params);
  return {
    action: "diff",
    fields: records.map((record) => record.fields),
  };
}

function classifyPhase(params: Record<string, unknown>): Verdict {
  const records = recordFacts(params);
  const ledger = ledgerFacts(params);
  return { action: "classify", targets: classify(records, ledger).targets };
}

function reportPhase(params: Record<string, unknown>): Verdict {
  const records = recordFacts(params);
  const ledger = ledgerFacts(params);
  const apply = boolFact(params, "apply");
  const capRaw = intFact(params, "cap_raw");
  const cap = Math.max(0, capRaw);
  const rawOutcomes = params.outcomes;
  if (!Array.isArray(rawOutcomes)) {
    return fail("bad_facts", "team reconcile outcomes is not a list");
  }
  const outcomes = rawOutcomes.map((value) => {
    if (typeof value !== "boolean") {
      return fail("bad_facts", "team reconcile outcome is not boolean");
    }
    return value;
  });
  const result = classify(records, ledger);
  if (outcomes.length !== result.targets.length
      && outcomes.length !== 0) {
    return fail(
      "bad_facts", "team reconcile outcomes do not match targets");
  }
  const applied = outcomes.filter(Boolean).length;
  const failurePositions = result.targets
    .map((_, position) => position)
    .filter((position) => outcomes[position] === false);
  return {
    action: "report",
    apply,
    store_total: records.length,
    ledger_team_total: ledger.length,
    matched: result.matched,
    missing_in_ledger: result.missing.length,
    mismatched: result.mismatched.length,
    conflicts: result.conflicts.length,
    orphans_in_ledger: result.orphans.length,
    manual_override: result.manual.length,
    applied,
    failure_total: failurePositions.length,
    failure_positions: failurePositions.slice(0, cap),
    zero_diff: result.missing.length === 0
      && result.mismatched.length === 0
      && result.conflicts.length === 0
      && result.orphans.length === 0,
    samples: {
      missing_in_ledger: result.missing.slice(0, cap),
      mismatched: result.mismatched.slice(0, cap),
      conflicts: result.conflicts.slice(0, cap),
      orphans_in_ledger: result.orphans.slice(0, cap),
      manual_override: result.manual.slice(0, cap),
    },
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "team_reconcile") {
    return fail(
      "unknown_method", `unknown team reconcile method: ${method}`);
  }
  switch (params.phase) {
    case "diff":
      return diffPhase(params);
    case "classify":
      return classifyPhase(params);
    case "report":
      return reportPhase(params);
    default:
      return fail(
        "bad_facts",
        `unknown team reconcile phase: ${String(params.phase)}`,
      );
  }
}

export interface TeamReconcileRequest {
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

export function dispatchTeamReconcile(
  request: TeamReconcileRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.team_reconcile_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TeamReconcileRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTeamReconcile(request),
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
