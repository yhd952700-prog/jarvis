// Verification checklist core: the delivery-verification
// checklist judgement (seven items derived from landed
// evidence -- run status, step statuses, audit trail
// presence with manual-check events excluded against
// circular self-proof, audit chain integrity outcome,
// approval resolution, teach/test items with no landed
// evidence source staying pending -- manual check only
// fills a pending item and never overrides passed/failed
// evidence, summary counts, and the check action
// already_checked / failed_conflict / proceed) as
// deterministic verdicts. This core stores nothing and
// reads nothing -- Python keeps the workflow store, the
// audit store, chain verification execution, item
// labels/sources, evidence text, actor/comment rendering
// and timestamps as single truth and passes typed facts
// only: status enum strings, timestamp facts (truthiness,
// numeric value or code points), event action strings,
// counts and indices. Run ids, step names, evidence
// text, the checking actor, comments, user text and
// credentials never cross IPC (bad steps and the manual
// event return as indices into the caller's own lists).
//
// Upstream provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried
// over from the deleted Python judgement in
// src/gateway/verification.py): the rules are JARVIS's
// own judgement, moved here verbatim so checklist
// classification has ONE authority; the Python copy is
// deleted. Quirks preserved: a chain-verify error
// leaves the chain item pending AND skips the manual
// override for it (the deleted code continued past the
// override); the audit-trail total is audit_count -
// listed events + real events; step/approval checked_at
// is the max of finished-or-updated-or-0 with the
// passed branches dropping a falsy max to none while
// the failed-steps branch keeps it; the latest manual
// event per known item wins; unknown manual item ids
// are ignored.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// checklist judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no checklist verdict is
// fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class VerificationChecklistCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "VerificationChecklistCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new VerificationChecklistCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

const MANUAL_CHECK_ACTION = "verification.checklist.manual_check";
const ITEM_IDS = [
  "run_completed",
  "steps_all_completed",
  "audit_trail_present",
  "audit_chain_intact",
  "approvals_resolved",
  "teach_record",
  "test_results",
] as const;

interface Fact {
  truthy: boolean;
  kind: string; // "num" | "str" | "none" | "other"
  num: number | null;
  special: string | null; // "inf" | "-inf" | "nan"
  codepoints: number[];
}

function asFact(value: unknown): Fact {
  const obj = asObj(value);
  return {
    truthy: obj.truthy === true,
    kind: typeof obj.kind === "string" ? obj.kind : "none",
    num: typeof obj.num === "number" ? obj.num : null,
    special: typeof obj.special === "string" ? obj.special : null,
    codepoints: asList(obj.codepoints).filter(
      (c): c is number => typeof c === "number",
    ),
  };
}

const ZERO_FACT: Fact = {
  truthy: false, kind: "num", num: 0, special: null, codepoints: [],
};

// Python `a or b or 0` selection over timestamp facts.
function pickFact(primary: Fact, fallback: Fact): Fact {
  if (primary.truthy) return primary;
  if (fallback.truthy) return fallback;
  return ZERO_FACT;
}

function factValue(fact: Fact): number {
  if (fact.special === "inf") return Infinity;
  if (fact.special === "-inf") return -Infinity;
  if (fact.special === "nan") return NaN;
  return fact.num ?? 0;
}

// Python max() over the picked facts: first maximal wins,
// mixed comparable kinds raise TypeError in Python, and
// NaN comparisons are all false so position decides.
function maxFactIndex(facts: Fact[]): number {
  let best = 0;
  for (let i = 1; i < facts.length; i += 1) {
    const a = facts[i];
    const b = facts[best];
    if (a.kind !== b.kind) {
      fail("type_error", "timestamp facts of mixed kinds are not comparable");
    }
    let greater: boolean;
    if (a.kind === "str") {
      greater = false;
      const len = Math.min(a.codepoints.length, b.codepoints.length);
      for (let j = 0; j < len; j += 1) {
        if (a.codepoints[j] !== b.codepoints[j]) {
          greater = a.codepoints[j] > b.codepoints[j];
          break;
        }
        if (j === len - 1) {
          greater = a.codepoints.length > b.codepoints.length;
        }
      }
    } else if (a.kind === "num") {
      greater = factValue(a) > factValue(b);
    } else {
      fail("type_error", "timestamp facts are not comparable");
    }
    if (greater) best = i;
  }
  return best;
}

interface ItemVerdict {
  status: string;
  evidence_kind: string;
  checked_source: string; // selector the adapter renders from
  checked_index: number;
  checked_present: boolean;
  manual_event_index: number;
  bad_indices: number[];
  audit_total: number;
  first_real_index: number;
  chain_total_events: number;
  check_action: string;
}

function verdict(partial: Partial<ItemVerdict>): ItemVerdict {
  return {
    status: "pending",
    evidence_kind: "pending",
    checked_source: "none",
    checked_index: -1,
    checked_present: false,
    manual_event_index: -1,
    bad_indices: [],
    audit_total: 0,
    first_real_index: -1,
    chain_total_events: 0,
    check_action: "proceed",
    ...partial,
  };
}

function checklistVerdict(params: Obj): Obj {
  const steps = asList(params.steps).map(asObj);
  const approvals = asList(params.approvals).map(asObj);
  const terminal = new Set(
    asList(params.terminal_statuses).filter(
      (s): s is string => typeof s === "string",
    ),
  );
  const eventActions = asList(params.event_actions);
  const realIndices: number[] = [];
  eventActions.forEach((action, index) => {
    if (action !== MANUAL_CHECK_ACTION) realIndices.push(index);
  });
  // Latest manual event per known item wins.
  const manualByItem = new Map<string, number>();
  for (const entry of asList(params.manual_events)) {
    const obj = asObj(entry);
    const itemId = typeof obj.item_id === "string" ? obj.item_id : "";
    const eventIndex = typeof obj.event_index === "number"
      ? obj.event_index
      : -1;
    if ((ITEM_IDS as readonly string[]).includes(itemId)) {
      manualByItem.set(itemId, eventIndex);
    }
  }

  const items: ItemVerdict[] = [];
  const manualBlocked = new Set<number>();

  // 1) run_completed
  const runStatus = typeof params.run_status === "string"
    ? params.run_status
    : "";
  if (runStatus === "completed") {
    items.push(verdict({
      status: "passed", evidence_kind: "run_completed",
      checked_source: "run_finished", checked_present: true,
    }));
  } else if (runStatus === "failed" || runStatus === "cancelled") {
    const finished = asFact(params.run_finished);
    items.push(verdict({
      status: "failed", evidence_kind: "run_failed",
      checked_source: finished.truthy ? "run_finished" : "run_updated",
      checked_present: true,
    }));
  } else {
    items.push(verdict({}));
  }

  // 2) steps_all_completed
  if (steps.length === 0) {
    items.push(verdict({}));
  } else {
    const badIndices: number[] = [];
    let done = 0;
    steps.forEach((step, index) => {
      const status = typeof step.status === "string" ? step.status : "";
      if (status === "failed" || status === "rejected" ||
          status === "cancelled") {
        badIndices.push(index);
      }
      if (status === "completed") done += 1;
    });
    const picked = steps.map((step) =>
      pickFact(asFact(step.finished), asFact(step.updated)));
    if (badIndices.length > 0) {
      const badPicked = badIndices.map((i) => picked[i]);
      const best = badIndices[maxFactIndex(badPicked)];
      items.push(verdict({
        status: "failed", evidence_kind: "steps_failed",
        checked_source: "step", checked_index: best,
        checked_present: true, bad_indices: badIndices,
      }));
    } else if (done === steps.length) {
      const best = maxFactIndex(picked);
      items.push(verdict({
        status: "passed", evidence_kind: "steps_completed",
        checked_source: "step", checked_index: best,
        checked_present: picked[best].truthy,
      }));
    } else {
      items.push(verdict({}));
    }
  }

  // 3) audit_trail_present (manual-check events excluded)
  if (realIndices.length > 0) {
    const auditTotalCount = typeof params.audit_total_count === "number"
      ? params.audit_total_count
      : 0;
    items.push(verdict({
      status: "passed", evidence_kind: "audit_trail",
      checked_source: "event", checked_index: realIndices[0],
      checked_present: true,
      audit_total: auditTotalCount - eventActions.length +
        realIndices.length,
      first_real_index: realIndices[0],
    }));
  } else {
    items.push(verdict({}));
  }

  // 4) audit_chain_intact
  const chainState = typeof params.chain_state === "string"
    ? params.chain_state
    : "not_run";
  const chainTotal = typeof params.chain_total_events === "number"
    ? params.chain_total_events
    : 0;
  if (realIndices.length === 0 || chainState === "not_run") {
    items.push(verdict({}));
  } else if (chainState === "error") {
    // Deleted Python continued past the manual override here.
    manualBlocked.add(items.length);
    items.push(verdict({ evidence_kind: "chain_error" }));
  } else if (chainState === "ok") {
    items.push(verdict({
      status: "passed", evidence_kind: "chain_ok",
      checked_source: "now", checked_present: true,
      chain_total_events: chainTotal,
    }));
  } else {
    items.push(verdict({
      status: "failed", evidence_kind: "chain_failed",
      checked_source: "now", checked_present: true,
      chain_total_events: chainTotal,
    }));
  }

  // 5) approvals_resolved
  if (approvals.length === 0) {
    items.push(verdict({}));
  } else {
    const unresolved = approvals.filter((approval) =>
      !terminal.has(
        typeof approval.status === "string" ? approval.status : "",
      )).length;
    if (unresolved > 0) {
      items.push(verdict({}));
    } else {
      const picked = approvals.map((approval) =>
        pickFact(asFact(approval.decided), asFact(approval.updated)));
      const best = maxFactIndex(picked);
      items.push(verdict({
        status: "passed", evidence_kind: "approvals_resolved",
        checked_source: "approval", checked_index: best,
        checked_present: picked[best].truthy,
      }));
    }
  }

  // 6/7) teach_record / test_results: no landed evidence source.
  items.push(verdict({}));
  items.push(verdict({}));

  // Manual check only fills pending, never overrides evidence.
  items.forEach((item, index) => {
    const manualIndex = manualByItem.get(ITEM_IDS[index]);
    if (manualIndex !== undefined && item.status === "pending" &&
        !manualBlocked.has(index)) {
      item.status = "passed";
      item.evidence_kind = "manual";
      item.checked_source = "manual_event";
      item.checked_index = manualIndex;
      item.checked_present = true;
      item.manual_event_index = manualIndex;
    }
    item.check_action = item.status === "passed"
      ? "already_checked"
      : item.status === "failed"
        ? "failed_conflict"
        : "proceed";
  });

  const summary = { total: items.length, passed: 0, failed: 0, pending: 0 };
  for (const item of items) {
    if (item.status === "passed") summary.passed += 1;
    else if (item.status === "failed") summary.failed += 1;
    else summary.pending += 1;
  }
  return { items, summary };
}

export interface VerificationChecklistRequest {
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

export function dispatchVerificationChecklist(
  request: VerificationChecklistRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.verification_checklist_space_id);
  switch (request.method) {
    case "checklist":
      return checklistVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown verification checklist method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as VerificationChecklistRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchVerificationChecklist(request),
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
