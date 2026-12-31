// Health judgement core: the CLI health judgement
// (overall status priority unhealthy > degraded >
// unknown > healthy, per-status counts, readiness and
// unready indices, liveness from the process status,
// process/disk probe tiering with the disk 0.90 usage
// boundary, history hours filtering and limit slicing
// with Python slice semantics) as deterministic
// verdicts. This core stores nothing and reads
// nothing -- Python keeps the component registry,
// probe execution (system_metrics / shutil), messages,
// timestamps and all rendering as single truth and
// passes typed facts only: status enum strings,
// probe success booleans, the measured disk used
// fraction, history entry time deltas and the limit.
// Component names, messages, paths, user text and
// credentials never cross IPC (unready components
// return as indices into the caller's own list).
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
// src/cli/health_commands.py): the rules are JARVIS's
// own judgement, moved here verbatim so health
// classification has ONE authority; the Python copy is
// deleted. Quirks preserved: an empty component set
// is overall healthy and ready (all() of nothing);
// a status outside the four enum values counts
// nowhere, does not lower the overall status, yet
// still makes its component unready; liveness is
// dead only on an explicitly unhealthy process probe
// (unknown or any other value is alive); disk is
// degraded at exactly 0.90 used fraction; history
// filtering applies only when hours is truthy and
// the limit slice keeps Python negative-limit
// semantics.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// health judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no health verdict is
// fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class HealthJudgementCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "HealthJudgementCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new HealthJudgementCoreError(reason, message, params);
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

const DISK_DEGRADED_USAGE = 0.9;

function judgeVerdict(params: Obj): Obj {
  const statuses = asList(params.statuses);
  const counts = { healthy: 0, degraded: 0, unhealthy: 0, unknown: 0 };
  const unready: number[] = [];
  statuses.forEach((status, index) => {
    if (status === "healthy") counts.healthy += 1;
    else if (status === "degraded") counts.degraded += 1;
    else if (status === "unhealthy") counts.unhealthy += 1;
    else if (status === "unknown") counts.unknown += 1;
    if (status !== "healthy") unready.push(index);
  });
  const overall = counts.unhealthy > 0
    ? "unhealthy"
    : counts.degraded > 0
      ? "degraded"
      : counts.unknown > 0
        ? "unknown"
        : "healthy";
  return {
    overall,
    counts,
    ready: unready.length === 0,
    unready_indices: unready,
    alive: params.process_present === true
      ? params.process_status !== "unhealthy"
      : null,
  };
}

function probeVerdict(params: Obj): Obj {
  if (params.ok !== true) return { status: "unknown" };
  if (params.probe_kind === "disk") {
    const fraction = params.used_fraction;
    const special = asObj(fraction).special;
    return {
      status: special === "inf" ||
          (typeof fraction === "number" && fraction >= DISK_DEGRADED_USAGE)
        ? "degraded"
        : "healthy",
    };
  }
  return { status: "healthy" };
}

function historyVerdict(params: Obj): Obj {
  const deltas = asList(params.deltas);
  let indices = deltas.map((_, index) => index);
  if (params.hours_truthy === true) {
    indices = indices.filter((index) => {
      const delta = deltas[index];
      return typeof delta === "number" && delta >= 0;
    });
  }
  const limit = typeof params.limit === "number" ? params.limit : 0;
  const end = limit >= 0
    ? Math.min(limit, indices.length)
    : Math.max(indices.length + limit, 0);
  return { indices: indices.slice(0, end) };
}

export interface HealthJudgementRequest {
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

export function dispatchHealthJudgement(
  request: HealthJudgementRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.health_judgement_space_id);
  switch (request.method) {
    case "judge":
      return judgeVerdict(params);
    case "probe":
      return probeVerdict(params);
    case "history":
      return historyVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown health judgement method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as HealthJudgementRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchHealthJudgement(request),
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
