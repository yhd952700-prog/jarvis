// Team summary judgement core: the team summary
// judgement of the team face (member failed /
// running / escalated buckets and counts; task
// completed / failed / blocked / pending buckets,
// summary line selection order with error-fallback
// selection, entry fallback selection) as a
// deterministic plan. This core stores nothing
// and reads nothing -- Python keeps the team
// store as single truth and passes typed facts
// only: per-phase status comparison outcomes,
// access / format / truthiness error-outcome
// facts and presence booleans. Roles, titles,
// errors, results, sources, artifacts, task ids
// and member names never cross IPC; Python
// refills them locally by index.
//
// Upstream provenance: validator judgement form
// after Paperclip (MIT, commit
// 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level
// licence: packages/shared/package.json declares
// "license": "MIT", covered by the repository root
// LICENSE (MIT); no upstream root NOTICE, and no
// enterprise/ee/AGPL/BSL/SSPL code in these paths.
// See sidecar/NOTICE.md and
// compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/team_store.py team_summary and
// src/ai/team_service.py summarize): the rules are
// JARVIS's own judgement, moved here verbatim so
// team summary selection has ONE authority; the
// Python copy is deleted. Python evaluation order
// is preserved exactly: bucket comprehensions run
// phase-major (done, then failed, then blocked,
// then pending) over every task, summary lines
// run failed, then blocked, then pending, entry
// construction runs completed, failed, blocked,
// pending; member failed bucket runs before the
// running bucket, and the escalated count runs
// last. A task whose status compares equal to
// several bucket statuses lands in several
// buckets, exactly as the comprehensions did.
// Error-outcome facts replay at the phase and
// row where the deleted code would have raised.
// Sidecar unavailable fails closed in Python: no
// team summary verdict is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: team summary is read under the viewer
// gate the gateway owns and travels under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class TeamSummaryCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "TeamSummaryCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new TeamSummaryCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function pythonError(fact: Obj): never {
  const type = typeof fact.error_type === "string"
    ? fact.error_type
    : "ValueError";
  const message = typeof fact.message === "string"
    ? fact.message
    : "python access failed";
  const params: Record<string, unknown> = {};
  if (typeof fact.key === "string") params.key = fact.key;
  return fail(`python_error_${type}`, message, params);
}

function replay(fact: Obj): void {
  if (fact.kind === "error") pythonError(fact);
}

function boolFact(fact: Obj): boolean {
  replay(fact);
  return fact.value === true;
}

const BUCKETS = ["completed", "failed", "blocked", "pending"] as const;

function summarizePlan(params: Obj): Record<string, unknown> {
  const tasks = (Array.isArray(params.tasks) ? params.tasks : [])
    .map(asObj);
  const buckets: Record<string, number[]> = {
    completed: [],
    failed: [],
    blocked: [],
    pending: [],
  };

  // Bucket comprehensions, phase-major: the done
  // comprehension scans every task before the
  // failed one starts, and so on.
  for (let phase = 0; phase < BUCKETS.length; phase += 1) {
    tasks.forEach((task, index) => {
      const status = asObj(task.status);
      if (status.kind === "error") {
        // Access error: raised by the first (done)
        // comprehension at this row; later phases
        // are unreachable.
        if (phase === 0) pythonError(status);
        return;
      }
      const phases = Array.isArray(status.phases) ? status.phases : [];
      const outcome = asObj(phases[phase]);
      if (boolFact(outcome)) buckets[BUCKETS[phase]].push(index);
    });
  }

  // Summary lines: failed, then blocked, then
  // pending, each in bucket order.
  const lines: Record<string, unknown>[] = [];
  for (const kind of ["failed", "blocked", "pending"] as const) {
    for (const index of buckets[kind]) {
      const task = tasks[index];
      replay(asObj(task.line_head));
      let errorFallback = false;
      if (kind === "pending") {
        replay(asObj(task.line_status));
      } else {
        const lineError = asObj(task.line_error);
        replay(lineError);
        errorFallback = lineError.present !== true;
      }
      lines.push({ index, kind, error_fallback: errorFallback });
    }
  }

  // Entry construction: completed, failed,
  // blocked, pending.
  const entryFlags: (Record<string, unknown> | null)[] =
    tasks.map(() => null);
  for (const kind of BUCKETS) {
    for (const index of buckets[kind]) {
      const entry = asObj(tasks[index].entry);
      replay(entry);
      entryFlags[index] = {
        result_present: entry.result_present === true,
        sources_present: entry.sources_present === true,
        artifacts_present: entry.artifacts_present === true,
        error_present: entry.error_present === true,
      };
    }
  }

  return {
    completed: buckets.completed,
    failed: buckets.failed,
    blocked: buckets.blocked,
    pending: buckets.pending,
    done_count: buckets.completed.length,
    unfinished_count: buckets.failed.length +
      buckets.pending.length + buckets.blocked.length,
    lines,
    entry_flags: entryFlags,
  };
}

function teamSummaryPlan(params: Obj): Record<string, unknown> {
  const members = (Array.isArray(params.members) ? params.members : [])
    .map(asObj);

  const failed: number[] = [];
  members.forEach((member, index) => {
    if (boolFact(asObj(member.failed_status))) {
      replay(asObj(member.failed_entry));
      failed.push(index);
    }
  });

  const running: number[] = [];
  const runningFlags: (Record<string, unknown> | null)[] =
    members.map(() => null);
  members.forEach((member, index) => {
    const state = asObj(member.running_state);
    replay(state);
    if (state.kind === "present") {
      const entry = asObj(member.running_entry);
      replay(entry);
      running.push(index);
      runningFlags[index] = {
        title_present: entry.title_present === true,
        step_index_present: entry.step_index_present === true,
        step_total_present: entry.step_total_present === true,
      };
    }
  });

  let escalated = 0;
  for (const index of failed) {
    if (boolFact(asObj(members[index].escalated_truthy))) {
      escalated += 1;
    }
  }

  return {
    total_members: members.length,
    running,
    failed,
    running_count: running.length,
    failed_count: failed.length,
    escalated_count: escalated,
    running_flags: runningFlags,
  };
}

export interface TeamSummaryRequest {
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

export function dispatchTeamSummary(
  request: TeamSummaryRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.team_summary_space_id);
  switch (request.method) {
    case "summarize":
      return summarizePlan(params);
    case "team_summary":
      return teamSummaryPlan(params);
    default:
      return fail(
        "unknown_method",
        `unknown team summary method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as TeamSummaryRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchTeamSummary(request),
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
