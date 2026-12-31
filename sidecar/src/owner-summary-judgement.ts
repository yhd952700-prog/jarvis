// Owner summary judgement core: the deterministic
// verdicts behind src/gateway/owner_summary.py --
// the five-count read-only aggregation (pending
// approvals / failed / running / completed in the
// last 24 hours / unread notifications), the
// completed-window arithmetic (generated_at minus
// 86400 seconds, closed interval), the per-source
// success/failure verdict (a source that cannot be
// read reports a null count with available=false
// and the fixed retry error, never a fabricated
// zero), and the overall availability verdict
// (available only when every source is available).
// The former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and reads
// nothing -- Python probes the five sources in the
// old order, extracting typed facts only: the
// generated-at kind/value and, per source, an
// ok boolean plus the count as a decimal string
// (exact for counts beyond the JS safe integer).
// Viewer, principal, owners, visible Space ids and
// exception text never cross IPC and are refilled
// locally; the source queries, int coercion and
// logging stay Python probe/data-plane work. A
// core outage fails closed: no summary verdict is
// fabricated.
//
// Provenance: validator judgement form after
// Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77,
// packages/shared/src/validators/*; packages/shared
// package.json license=MIT, root LICENSE MIT; no
// enterprise/ee/AGPL/BSL/SSPL paths), upstream not
// checked out or copied; see sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden:
// Python source queries, coercion probes and
// exception logging stay Python; only their typed
// facts enter IPC. Quirks preserved: the completed
// window is the last 24 hours ending at
// generated_at (future completions and empty
// completed_at never count -- enforced by the
// ledger query bounds this core computes), empty
// data reports a real zero, an unreadable source
// reports null (never rendered as zero), and the
// five counts keep the legacy key/source order.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: the summary aggregates across the viewer's
// visible Spaces, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class OwnerSummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "OwnerSummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new OwnerSummaryCoreError(reason, message, params);
}

type Verdict = Record<string, unknown>;

function asObj(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asArr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

const COMPLETED_WINDOW_SECONDS = 24 * 60 * 60;
const COMPLETED_HOURS = 24;
const SOURCE_ERROR = "暂时读不到，请稍后重试。";
const ROWS: ReadonlyArray<readonly [string, string]> = [
  ["pending_approvals", "workflow_approvals"],
  ["failed_tasks", "task_ledger"],
  ["running_tasks", "task_ledger"],
  ["completed_last_24h", "task_ledger"],
  ["unread_notifications", "notifications"],
];

function generatedValue(
  params: Record<string, unknown>,
): number {
  const kind = params.generated_kind;
  if (kind === "pos_inf") return Number.POSITIVE_INFINITY;
  if (kind === "neg_inf") return Number.NEGATIVE_INFINITY;
  if (kind === "nan") return Number.NaN;
  if (kind !== "finite") {
    return fail(
      "bad_facts",
      "owner summary fact generated_kind is not known");
  }
  const value = params.generated_value;
  if (typeof value !== "number" || !Number.isFinite(value)) {
    return fail(
      "bad_facts",
      "owner summary fact generated_value is not finite");
  }
  return value;
}

function kindOf(value: number): string {
  if (Number.isNaN(value)) return "nan";
  if (value === Number.POSITIVE_INFINITY) return "pos_inf";
  if (value === Number.NEGATIVE_INFINITY) return "neg_inf";
  return "finite";
}

function judgeWindow(
  params: Record<string, unknown>,
): Verdict {
  const generated = generatedValue(params);
  const since = generated - COMPLETED_WINDOW_SECONDS;
  return {
    completed_hours: COMPLETED_HOURS,
    completed_since_kind: kindOf(since),
    completed_since_value: Number.isFinite(since) ? since : null,
  };
}

function judgeSummary(
  params: Record<string, unknown>,
): Verdict {
  const generated = generatedValue(params);
  const since = generated - COMPLETED_WINDOW_SECONDS;
  const facts = asArr(params.rows);
  if (facts.length !== ROWS.length) {
    return fail(
      "bad_facts",
      "owner summary fact rows is not five rows");
  }
  let available = true;
  const rows = ROWS.map(([key, source], index) => {
    const fact = asObj(facts[index]);
    if (typeof fact.ok !== "boolean") {
      return fail(
        "bad_facts",
        `owner summary fact rows[${index}].ok is not boolean`);
    }
    if (!fact.ok) {
      available = false;
      return {
        key,
        source,
        available: false,
        count: null,
        error: SOURCE_ERROR,
      };
    }
    if (typeof fact.count !== "string"
        || !/^-?\d+$/.test(fact.count)) {
      return fail(
        "bad_facts",
        `owner summary fact rows[${index}].count `
        + "is not a decimal string");
    }
    return {
      key,
      source,
      available: true,
      count: fact.count,
      error: null,
    };
  });
  return {
    rows,
    available,
    completed_hours: COMPLETED_HOURS,
    completed_since_kind: kindOf(since),
    completed_since_value: Number.isFinite(since) ? since : null,
  };
}

function judge(
  method: string,
  params: Record<string, unknown>,
): Verdict {
  if (method !== "summary") {
    return fail(
      "unknown_method",
      `unknown owner summary method: ${method}`);
  }
  if (params.phase === "window") return judgeWindow(params);
  if (params.phase === "summary") return judgeSummary(params);
  return fail(
    "unknown_phase",
    `unknown owner summary phase: ${String(params.phase)}`);
}

export interface OwnerSummaryRequest {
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

export function dispatchOwnerSummary(
  request: OwnerSummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.owner_summary_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as OwnerSummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchOwnerSummary(request),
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
