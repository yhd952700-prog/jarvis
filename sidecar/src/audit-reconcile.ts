// Approval/audit reconciliation gap-classification core: given the
// decided/pending/expired approval rows, the audit events matched to
// each approval (decided/expired/requested/card_created), and the
// chain verify/coverage facts, judge every gap (missing, duplicate,
// mismatched or orphan decided events; missing expired/requested/
// card_created events; chain integrity and coverage holes) with
// severity, message, totals and counts. Deterministic judgement
// only: this core reads no store, writes no report and never touches
// the audit chain -- Python keeps the store queries, the chain
// verification execution, the report file and the nightly schedule
// as single truth and applies the verdict.
//
// Upstream provenance: approval decision/validator form after
// Paperclip (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/approval.ts and
// packages/db/src/schema/approvals.ts. Directory-level licence:
// packages/shared and packages/db package.json declare
// "license": "MIT", covered by the repository root LICENSE (MIT);
// no upstream root NOTICE, no enterprise/ee/AGPL/BSL/SSPL code in
// these paths. See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from the
// deleted Python judgement in src/workflow/audit_reconciliation.py):
// - The gap kinds, severities, message texts (including Python %r
//   quoting in the mismatch message), gap order, totals/counts and
//   the chain coverage-hole rule are JARVIS's own judgement, moved
//   here verbatim so reconciliation judgement has ONE authority;
//   the Python copy is deleted.
// - Event matching (correlation_id lookup, details.action /
//   details.approval_id filter, event_id de-duplication) and chain
//   verify/coverage execution stay in Python as data seams; only
//   their facts cross the IPC boundary. Approval rows cross without
//   their space_id: the nightly run is global, so the call travels
//   under the global_legacy bucket (routines precedent) and the
//   bucket grants nothing.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. Sidecar
//   unavailable fails closed in Python: the nightly job raises and
//   retries -- no zero-gap report is ever fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class AuditReconcileError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "AuditReconcileError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new AuditReconcileError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return typeof value === "object" && value !== null && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asList(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map((item) => asObj(item)) : [];
}

// Python %r for the values the mismatch message can carry (decision
// and status strings in practice; None/bool/number kept faithful).
function pyRepr(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (value === true) return "True";
  if (value === false) return "False";
  if (typeof value === "number") return String(value);
  const text = String(value);
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  let out = quote;
  for (const ch of text) {
    if (ch === quote || ch === "\\") out += `\\${ch}`;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else out += ch;
  }
  return `${out}${quote}`;
}

// Python %s for the coverage message counts.
function pyStr(value: unknown): string {
  if (value === null || value === undefined) return "None";
  if (value === true) return "True";
  if (value === false) return "False";
  return String(value);
}

function eventRef(event: Obj): Obj {
  return {
    event_id: event.event_id ?? null,
    seq: event.seq ?? null,
    event_hash: event.event_hash ?? null,
    timestamp: event.timestamp ?? null,
    correlation_id: event.correlation_id ?? null,
  };
}

export interface ReconcileVerdict {
  totals: Obj;
  gaps: Obj[];
  counts: Obj;
  chain: Obj;
}

export function reconcile(params: Obj): ReconcileVerdict {
  const approvals = asObj(params.approvals);
  const decided = asList(approvals.decided);
  const pending = asList(approvals.pending);
  const expired = asList(approvals.expired);
  const gaps: Obj[] = [];
  const totals: Obj = {
    decided: decided.length,
    pending: pending.length,
    expired: expired.length,
    checked: 0,
  };

  const gap = (
    severity: string,
    kind: string,
    approval: Obj,
    message: string,
    events: Obj[] = [],
  ): void => {
    gaps.push({
      severity,
      kind,
      approval_id: approval.approval_id ?? null,
      run_id: approval.run_id ?? null,
      status: approval.status ?? null,
      decision: approval.status === "approved" ||
          approval.status === "rejected"
        ? approval.status
        : null,
      decided_by: approval.decided_by ?? null,
      decided_at: approval.decided_at ?? null,
      message,
      events: events.map((event) => eventRef(event)),
    });
  };
  const chainGap = (severity: string, kind: string, message: string): void => {
    gaps.push({
      severity,
      kind,
      approval_id: null,
      run_id: null,
      status: null,
      decision: null,
      decided_by: null,
      decided_at: null,
      message,
      events: [],
    });
  };
  const eventsOf = (approval: Obj, action: string): Obj[] =>
    asList(asObj(approval.events)[action]);

  // -- decided approvals: exactly one matching decided event required.
  for (const approval of decided) {
    const events = eventsOf(approval, "decided");
    if (events.length === 0) {
      gap(
        "critical",
        "missing_decided_event",
        approval,
        `状态库显示已决定（${pyStr(approval.status)}），审计链内无 ` +
          "workflow.approval.decided 事件（#27-3 类缺口，不可补插，" +
          "以状态库为准）。",
      );
      continue;
    }
    if (events.length > 1) {
      gap(
        "warning",
        "duplicate_decided_events",
        approval,
        `审计链内有 ${events.length} 条决定事件（应恰好 1 条；` +
          "多余的为崩溃重试残留）。",
        events,
      );
    }
    for (const event of events) {
      const eventDecision = event.decision ?? null;
      if (eventDecision && eventDecision !== approval.status) {
        gap(
          "critical",
          "decision_mismatch",
          approval,
          `审计链决定事件的 decision=${pyRepr(eventDecision)} 与` +
            `状态库 ${pyRepr(approval.status ?? null)} 不一致。`,
          [event],
        );
      }
    }
  }

  // -- pending approvals: no decided event may exist yet.
  for (const approval of pending) {
    const events = eventsOf(approval, "decided");
    if (events.length > 0) {
      gap(
        "warning",
        "orphan_decided_event",
        approval,
        `审批仍 pending，但审计链内已有 ${events.length} 条决定事件` +
          "（写前审计行已落、状态提交前进程崩溃；可原样重试决定，" +
          "重试会复用该行）。",
        events,
      );
    }
  }

  // -- expired: expired event expected; a decided event is an orphan.
  for (const approval of expired) {
    if (eventsOf(approval, "expired").length === 0) {
      gap(
        "warning",
        "missing_expired_event",
        approval,
        "状态库显示已过期，审计链内无 workflow.approval.expired 事件。",
      );
    }
    const decidedEvents = eventsOf(approval, "decided");
    if (decidedEvents.length > 0) {
      gap(
        "warning",
        "orphan_decided_event",
        approval,
        `审批已过期，但审计链内有 ${decidedEvents.length} 条决定事件` +
          "（写前审计行残留）。",
        decidedEvents,
      );
    }
  }

  // -- creation events (best-effort provenance, warning only).
  for (const approval of [...decided, ...pending, ...expired]) {
    const kind = typeof approval.kind === "string" ? approval.kind : "";
    const runId = typeof approval.run_id === "string" ? approval.run_id : "";
    if (kind === "action_card") {
      if (eventsOf(approval, "card_created").length === 0) {
        gap(
          "warning",
          "missing_card_created_event",
          approval,
          "确认卡审批在审计链内无 workflow.approval.card_created 事件。",
        );
      }
    } else if (kind === "workflow" && runId) {
      if (eventsOf(approval, "requested").length === 0) {
        gap(
          "warning",
          "missing_requested_event",
          approval,
          "工作流审批在审计链内无 workflow.approval.requested 事件。",
        );
      }
    }
  }

  totals.checked = decided.length + pending.length + expired.length;

  // -- chain integrity (best-effort; failure to verify is itself noted).
  const verify = asObj(params.chain_verify);
  const chain: Obj = {
    verified: verify.verified ?? null,
    events: verify.events ?? null,
  };
  if (typeof verify.error === "string" && verify.error) {
    chain.error = verify.error;
  } else if (verify.verified === false) {
    chainGap(
      "critical",
      "chain_integrity_failed",
      "审计链完整性校验失败（verify_audit_integrity=False），" +
        "链本身不可信，需立即处理。",
    );
  }
  const coverage = asObj(params.chain_coverage);
  if (typeof coverage.error === "string" && coverage.error) {
    chain.coverage_error = coverage.error;
  } else {
    chain.coverage = {
      tail_seq: coverage.tail_seq ?? null,
      covered_through: coverage.covered_through ?? null,
      uncovered_events: coverage.uncovered_events ?? null,
      coverage_ratio: coverage.coverage_ratio ?? null,
    };
    const uncovered = Number(coverage.uncovered_events || 0);
    const checkpoints = Number(coverage.checkpoint_count || 0);
    if (uncovered > 0 && checkpoints > 0) {
      // Checkpoints exist but do not cover the tail: a real hole.
      // A fresh chain with zero checkpoints is "not yet
      // checkpoint-verified", not a gap; full verify is the strong
      // check for it.
      chainGap(
        "warning",
        "chain_coverage_gap",
        `审计链校验覆盖存在 ${pyStr(coverage.uncovered_events)} 个` +
          `未覆盖事件（已有 ${pyStr(coverage.checkpoint_count)} 个检查点）。`,
      );
    }
  }

  const critical = gaps.filter((item) => item.severity === "critical");
  const warning = gaps.filter((item) => item.severity === "warning");
  return {
    totals,
    gaps,
    counts: {
      total: gaps.length,
      critical: critical.length,
      warning: warning.length,
    },
    chain,
  };
}

export interface AuditReconcileRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  const space = typeof claimed === "string" ? claimed.trim() : "";
  if (!space) return; // unbound: envelope bucket carries the call
  if (space !== envelopeSpace) {
    fail(
      "space_mismatch",
      "payload space does not match the signed envelope space",
    );
  }
}

export function dispatchAuditReconcile(
  request: AuditReconcileRequest,
): Record<string, unknown> {
  const envelopeSpace = typeof request.space_id === "string"
    ? request.space_id.trim()
    : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = request.params ?? {};
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.approval_space_id);
  switch (request.method) {
    case "reconcile":
      return { ...reconcile(params) };
    default:
      return fail(
        "unknown_method",
        `unknown audit reconcile method: ${String(request.method)}`,
      );
  }
}

// One-shot test transport: request JSON on stdin, envelope JSON on
// stdout. The persistent sidecar host imports the dispatch instead.
const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as AuditReconcileRequest;
    process.stdout.write(
      JSON.stringify({ ok: true, result: dispatchAuditReconcile(request) }),
    );
  } catch (error) {
    const err = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: err.name, message: err.message, reason: err.reason },
      }),
    );
    process.exitCode = 1;
  }
}
