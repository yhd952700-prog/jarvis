// Skill usage core: the skill-library usage aggregation
// judgement (audit-row start / finish / approval_requested
// counts, ok / failed split, last_run_at / last_status
// conditional update, unknown-event zero buckets, empty
// skill skip, malformed-line skip, old non-dict row error
// order, -runs_started / skill_id sort and totals) as a
// deterministic unit plan. This core stores nothing and
// reads nothing -- Python keeps the audit files, skill
// ids, skill names and status text as single truth and
// passes typed facts only: row kind, opaque skill index
// and skill sort rank, event category, status_ok boolean
// and ts sort rank. Bucket first/last row indices map
// back locally for name / ts / status refill.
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
// src/gateway/skill_library.py usage_stats): the rules are
// JARVIS's own judgement, moved here verbatim so the
// usage aggregation has ONE authority; the Python copy
// is deleted. Quirks preserved: an unknown event still
// creates a zero bucket; approval_requested never moves
// last_run_at; a finish whose ts equals the last run ts
// updates last_status, an older finish counts but moves
// nothing; a start never touches last_status; rows with
// an empty skill id and malformed JSON lines are skipped;
// a non-dict JSON row raises the old AttributeError in
// sequence. Sidecar unavailable fails closed in Python:
// usage_stats refuses instead of fabricating usage.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// usage aggregation is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class SkillUsageCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "SkillUsageCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new SkillUsageCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function asArr(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map((v) => asObj(v)) : [];
}

function asStr(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function asBool(value: unknown): boolean {
  return value === true;
}

function asInt(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.trunc(value)
    : -1;
}

interface Bucket {
  skill: number;
  skillOrder: number;
  firstRow: number;
  runsStarted: number;
  runsFinished: number;
  runsOk: number;
  runsFailed: number;
  approvalRequests: number;
  lastRunRow: number;
  lastRunRank: number;
  lastStatusRow: number;
}

function aggregateVerdict(p: Obj): Record<string, unknown> {
  const rows = asArr(p.rows);
  const buckets = new Map<number, Bucket>();
  for (let index = 0; index < rows.length; index++) {
    const row = rows[index];
    const kind = asStr(row.kind);
    if (kind === "skip") continue;
    if (kind === "error") {
      return {
        error: { code: asStr(row.code) || "attribute", row_index: index },
      };
    }
    const skill = asInt(row.skill);
    if (skill < 0) continue;
    let bucket = buckets.get(skill);
    if (!bucket) {
      bucket = {
        skill,
        skillOrder: asInt(row.skill_order),
        firstRow: index,
        runsStarted: 0,
        runsFinished: 0,
        runsOk: 0,
        runsFailed: 0,
        approvalRequests: 0,
        lastRunRow: -1,
        lastRunRank: -1,
        lastStatusRow: -1,
      };
      buckets.set(skill, bucket);
    }
    const event = asStr(row.event);
    const tsRank = asInt(row.ts_rank);
    if (event === "start") {
      bucket.runsStarted++;
      if (tsRank >= bucket.lastRunRank) {
        bucket.lastRunRank = tsRank;
        bucket.lastRunRow = index;
      }
    } else if (event === "finish") {
      bucket.runsFinished++;
      if (asBool(row.status_ok)) bucket.runsOk++;
      else bucket.runsFailed++;
      if (tsRank >= bucket.lastRunRank) {
        bucket.lastRunRank = tsRank;
        bucket.lastRunRow = index;
        bucket.lastStatusRow = index;
      }
    } else if (event === "approval_requested") {
      bucket.approvalRequests++;
    }
  }
  const skills = [...buckets.values()]
    .sort(
      (a, b) =>
        b.runsStarted - a.runsStarted || a.skillOrder - b.skillOrder,
    )
    .map((bucket) => ({
      skill: bucket.skill,
      first_row: bucket.firstRow,
      runs_started: bucket.runsStarted,
      runs_finished: bucket.runsFinished,
      runs_ok: bucket.runsOk,
      runs_failed: bucket.runsFailed,
      approval_requests: bucket.approvalRequests,
      last_run_row: bucket.lastRunRow,
      last_status_row: bucket.lastStatusRow,
    }));
  return {
    skills,
    total_runs_started: skills.reduce((sum, s) => sum + s.runs_started, 0),
    total_runs_finished: skills.reduce(
      (sum, s) => sum + s.runs_finished,
      0,
    ),
  };
}

export interface SkillUsageRequest {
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

export function dispatchSkillUsage(
  request: SkillUsageRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.skill_usage_space_id);
  switch (request.method) {
    case "aggregate":
      return aggregateVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown skill usage method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as SkillUsageRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchSkillUsage(request),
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
