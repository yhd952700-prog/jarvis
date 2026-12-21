// Task dimensions core: the metrics task completion /
// cycle / dimension aggregation judgement (terminal-
// basis completion rate, no terminal tasks means a
// null rate never a fabricated 0%/100%; completed
// cycle sample with missing-time exclusions counted,
// p50/p90 from the numpy percentile authority, mean
// hours; status distribution; per-assignee and
// per-Space groups in sorted order with group
// completion and cycle), as a deterministic verdict.
// This core stores nothing and reads nothing -- Python
// keeps the task ledger rows as single truth and
// passes typed facts only: status category codes,
// opaque status/assignee/Space indices with sort
// ranks, cycle hours, and percentile outcome facts
// from the numpy percentile authority (percentile
// computation itself is not duplicated here). Status,
// assignee and Space strings refill locally in Python
// by index; no task id, Space id, assignee id, user
// content or credential crosses IPC.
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
// src/common/metrics_registry.py _completion /
// _cycle_stats / task_dimension_aggregate): the rules
// are JARVIS's own judgement, moved here verbatim so
// the verdict has ONE authority; the Python copy is
// deleted. Quirks preserved: completion counts raw
// status equality (completed/failed/cancelled, open
// set membership -- an unhashable status raises
// TypeError exactly where the deleted open-membership
// loop would, surfaced per group in sorted group
// order for dimensions); cycle eligibility is the
// stringified status equalling "completed" (a
// different test from completion, kept distinct);
// rates and cycle figures are round(x, 4) Python
// half-even on the exact binary value; mean is the
// left-to-right double sum over sample; empty cycle
// sample reports nulls with the exclusion count, and
// percentile refusals surface p50 before p90, overall
// cycle before assignee groups before Space groups,
// matching the deleted evaluation order. Core
// unavailable fails closed in Python: the call raises
// -- no metrics verdict is fabricated locally and no
// Python fallback decision path runs when the core is
// down.
// - Space guard layer + JSON dispatch are the JARVIS
//   seam: the signed envelope Space must match the
//   params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space.
//   Calls travel under the global_legacy bucket, which
//   grants nothing.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { roundDecimal } from "./usage-grouping.ts";

export const GLOBAL_SPACE = "global_legacy";

// Status category codes captured in Python extraction:
// 0 completed, 1 failed, 2 cancelled, 3 open, 4 other.
const CODE_COMPLETED = 0;
const CODE_FAILED = 1;
const CODE_CANCELLED = 2;
const CODE_OPEN = 3;

export class TaskDimensionsCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "TaskDimensionsCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new TaskDimensionsCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function err(error: string, message: string): Obj {
  return { error, message };
}

type PercentileOutcome =
  | { ok: true; value: number }
  | { ok: false; error: string; message: string };

function percentileOutcome(raw: unknown): PercentileOutcome {
  const fact = asObj(raw);
  if (fact.t === "error") {
    return {
      ok: false,
      error: typeof fact.class === "string" ? fact.class : "ValueError",
      message: typeof fact.message === "string" ? fact.message : "",
    };
  }
  return { ok: true, value: typeof fact.v === "number" ? fact.v : NaN };
}

function completionOf(codes: number[]): Obj {
  const total = codes.length;
  let completed = 0;
  let failed = 0;
  let cancelled = 0;
  let open = 0;
  for (const code of codes) {
    if (code === CODE_COMPLETED) completed += 1;
    else if (code === CODE_FAILED) failed += 1;
    else if (code === CODE_CANCELLED) cancelled += 1;
    else if (code === CODE_OPEN) open += 1;
  }
  const terminal = completed + failed + cancelled;
  return {
    total,
    completed,
    failed,
    cancelled,
    terminal,
    open,
    // Terminal-basis rate; no terminal tasks is null,
    // never a fabricated 0%/100%.
    completion_rate_terminal: terminal
      ? roundDecimal(completed / terminal, 4)
      : null,
    completion_rate_all: total
      ? roundDecimal(completed / total, 4)
      : null,
  };
}

function cycleOf(
  hours: Array<number | null>,
  p50Raw: unknown,
  p90Raw: unknown,
): Obj {
  const cycles: number[] = [];
  let excluded = 0;
  for (const value of hours) {
    if (value === null) excluded += 1;
    else cycles.push(value);
  }
  if (cycles.length === 0) {
    return {
      sample: 0,
      excluded_no_time: excluded,
      p50_hours: null,
      p90_hours: null,
      mean_hours: null,
    };
  }
  const p50 = percentileOutcome(p50Raw);
  if (!p50.ok) return err(p50.error, p50.message);
  const p90 = percentileOutcome(p90Raw);
  if (!p90.ok) return err(p90.error, p90.message);
  let sum = 0;
  for (const value of cycles) sum += value;
  return {
    sample: cycles.length,
    excluded_no_time: excluded,
    p50_hours: roundDecimal(p50.value, 4),
    p90_hours: roundDecimal(p90.value, 4),
    mean_hours: roundDecimal(sum / cycles.length, 4),
  };
}

function judgeCompletion(params: Obj): Obj {
  const codes = Array.isArray(params.codes)
    ? params.codes.map((c) => (typeof c === "number" ? c : 4))
    : [];
  return { error: null, ...completionOf(codes) };
}

// Cycle hours fact: finite number, null (excluded), or
// "inf" (extreme epoch difference overflowed; the
// percentile authority refuses it, surfaced in order).
function hoursFact(raw: unknown): number | null {
  if (typeof raw === "number") return raw;
  if (raw === "inf") return Infinity;
  return null;
}

function judgeCycle(params: Obj): Obj {
  const hours = Array.isArray(params.hours)
    ? params.hours.map(hoursFact)
    : [];
  const cycle = cycleOf(hours, params.p50, params.p90);
  if (cycle.error) return cycle;
  return { error: null, ...cycle };
}

interface Row {
  code: number;
  statusIndex: number;
  statusRank: number;
  assigneeIndex: number;
  assigneeRank: number;
  spaceIndex: number;
  spaceRank: number;
  cycleCompleted: boolean;
  hours: number | null;
  unhashable: boolean;
  unhashableType: string;
}

function asRow(raw: unknown): Row {
  const row = asObj(raw);
  const num = (v: unknown) => (typeof v === "number" ? v : 0);
  return {
    code: num(row.code),
    statusIndex: num(row.status_index),
    statusRank: num(row.status_rank),
    assigneeIndex: num(row.assignee_index),
    assigneeRank: num(row.assignee_rank),
    spaceIndex: num(row.space_index),
    spaceRank: num(row.space_rank),
    cycleCompleted: row.cycle_completed === true,
    hours: hoursFact(row.hours),
    unhashable: row.unhashable === true,
    unhashableType:
      typeof row.unhashable_type === "string" ? row.unhashable_type : "",
  };
}

function groupVerdicts(
  rows: Row[],
  key: "assignee" | "space",
  groupFacts: unknown,
): Obj[] | Obj {
  const facts = new Map<number, Obj>();
  if (Array.isArray(groupFacts)) {
    for (const raw of groupFacts) {
      const fact = asObj(raw);
      if (typeof fact.index === "number") facts.set(fact.index, fact);
    }
  }
  const buckets = new Map<number, { rank: number; rows: Row[] }>();
  for (const row of rows) {
    const index = key === "assignee" ? row.assigneeIndex : row.spaceIndex;
    const rank = key === "assignee" ? row.assigneeRank : row.spaceRank;
    let bucket = buckets.get(index);
    if (!bucket) {
      bucket = { rank, rows: [] };
      buckets.set(index, bucket);
    }
    bucket.rows.push(row);
  }
  const ordered = [...buckets.entries()].sort(
    (a, b) => a[1].rank - b[1].rank);
  const out: Obj[] = [];
  for (const [index, bucket] of ordered) {
    // The deleted _completion open-membership loop
    // hashes every row status in group order; an
    // unhashable status raises TypeError there, before
    // this group's cycle percentile refusals.
    const bad = bucket.rows.find((row) => row.unhashable);
    if (bad) {
      return err("TypeError", `unhashable type: '${bad.unhashableType}'`);
    }
    const fact = facts.get(index) ?? {};
    const cycle = cycleOf(
      bucket.rows.filter((r) => r.cycleCompleted).map((r) => r.hours),
      fact.p50,
      fact.p90,
    );
    if (cycle.error) return cycle;
    out.push({
      index,
      ...completionOf(bucket.rows.map((r) => r.code)),
      cycle,
    });
  }
  return out;
}

function judgeDimensions(params: Obj): Obj {
  const rows = Array.isArray(params.rows) ? params.rows.map(asRow) : [];
  const distribution = new Map<number, { rank: number; count: number }>();
  for (const row of rows) {
    let entry = distribution.get(row.statusIndex);
    if (!entry) {
      entry = { rank: row.statusRank, count: 0 };
      distribution.set(row.statusIndex, entry);
    }
    entry.count += 1;
  }
  const statusDistribution = [...distribution.entries()]
    .sort((a, b) => a[1].rank - b[1].rank)
    .map(([index, entry]) => [index, entry.count]);
  // Deleted evaluation order: status distribution,
  // overall cycle, assignee groups, Space groups.
  const overall = asObj(params.overall);
  const cycle = cycleOf(
    rows.filter((r) => r.cycleCompleted).map((r) => r.hours),
    overall.p50,
    overall.p90,
  );
  if (cycle.error) return cycle;
  const byAssignee = groupVerdicts(rows, "assignee", params.assignee_groups);
  if (!Array.isArray(byAssignee)) return byAssignee;
  const bySpace = groupVerdicts(rows, "space", params.space_groups);
  if (!Array.isArray(bySpace)) return bySpace;
  return {
    error: null,
    status_distribution: statusDistribution,
    cycle,
    by_assignee: byAssignee,
    by_space: bySpace,
  };
}

export interface TaskDimensionsRequest {
  space_id?: unknown;
  method?: unknown;
  params?: Obj;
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

export function dispatchTaskDimensions(
  request: TaskDimensionsRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.task_dimensions_space_id);
  switch (request.method) {
    case "completion":
      return judgeCompletion(params);
    case "cycle":
      return judgeCycle(params);
    case "dimensions":
      return judgeDimensions(params);
    default:
      return fail(
        "unknown_method",
        `unknown task dimensions method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TaskDimensionsRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTaskDimensions(request),
      }),
    );
  } catch (error) {
    const errObj = error as Error & { reason?: string };
    process.stdout.write(
      JSON.stringify({
        ok: false,
        error: { name: errObj.name, message: errObj.message, reason: errObj.reason },
      }),
    );
    process.exitCode = 1;
  }
}
