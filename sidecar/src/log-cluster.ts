// Log cluster core: the log-analysis judgement
// (input cap / truncation plan; level normalization
// WARN -> WARNING and unknown -> INFO, level counts
// in first-seen order, error count / rate, clustering
// by signature with per-cluster level counts and
// first/last timestamp selection, (-count, signature)
// ordering capped at 50 clusters, total /
// dropped-cross-space / cluster-total accounting) as
// a deterministic unit plan. This core stores nothing
// and reads nothing -- Python keeps log lines,
// parsing, redaction, signatures, samples and
// timestamps as single truth and passes typed facts
// only: presence, the cross-Space comparison outcome,
// a level category code, an opaque signature index
// with its sort rank, and timestamp truthiness. Log
// text, signatures, samples and timestamp values
// never cross IPC; Python refills them locally by
// index. Redaction stays in Python and runs before
// facts are extracted, so no plaintext ever reaches
// this core.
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
// src/tech_ops/log_analysis.py analyze): the rules are
// JARVIS's own judgement, moved here verbatim so log
// cluster analysis has ONE authority; the Python copy
// is deleted. Quirks preserved: the cap plan is a
// separate first call so Python only parses the lines
// this core admits; a cluster's first timestamp is
// its first record's timestamp even when falsy, and a
// later truthy timestamp replaces it only while it is
// still falsy, while last timestamp tracks the latest
// truthy one; level and per-cluster level counts keep
// first-seen insertion order; blank lines count
// nowhere and cross-Space records count only as
// dropped. Sidecar unavailable fails closed in
// Python: no cluster report is fabricated.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// calls travel under the request's real Space envelope
// (stripped); the signed envelope Space must match the
// params Space (enforced in server.ts), and a payload
// claiming a Space must claim the envelope Space. The
// per-record cross-Space comparison itself is a typed
// extraction outcome computed in Python against the
// exact requested Space, so record Space values never
// cross IPC either.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class LogClusterCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "LogClusterCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new LogClusterCoreError(reason, message, params);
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

const MAX_LINES = 5000;
const MAX_CLUSTERS = 50;
// Level category codes supplied by extraction:
// 0 DEBUG, 1 INFO, 2 WARNING, 3 WARN, 4 ERROR,
// 5 CRITICAL, 6 FATAL; anything else is unknown.
const LEVEL_NAMES = [
  "DEBUG",
  "INFO",
  "WARNING",
  "WARN",
  "ERROR",
  "CRITICAL",
  "FATAL",
];

function normalizedLevel(code: unknown): string {
  const name =
    typeof code === "number" && Number.isInteger(code)
      ? LEVEL_NAMES[code]
      : undefined;
  if (name === undefined) return "INFO";
  return name === "WARN" ? "WARNING" : name;
}

function rawCount(params: Obj): number {
  const value = params.raw_count;
  return typeof value === "number" && Number.isFinite(value) && value > 0
    ? Math.floor(value)
    : 0;
}

function planVerdict(params: Obj): Record<string, unknown> {
  const count = rawCount(params);
  return {
    state: "ok",
    take: Math.min(count, MAX_LINES),
    capped: count > MAX_LINES,
  };
}

interface Cluster {
  signatureIndex: number;
  signatureRank: number;
  count: number;
  levels: Map<string, number>;
  firstTsIndex: number;
  firstTsTruthy: boolean;
  lastTsIndex: number;
}

function analyzeVerdict(params: Obj): Record<string, unknown> {
  const records = asList(params.records);
  const levels = new Map<string, number>();
  const clusters = new Map<number, Cluster>();
  let total = 0;
  let droppedCrossSpace = 0;
  for (let i = 0; i < records.length; i++) {
    const record = records[i];
    if (record.present !== true) continue;
    if (record.cross_space === true) {
      droppedCrossSpace += 1;
      continue;
    }
    total += 1;
    const level = normalizedLevel(record.level_code);
    levels.set(level, (levels.get(level) ?? 0) + 1);
    const signatureIndex =
      typeof record.signature_index === "number"
        ? record.signature_index
        : -1;
    const tsTruthy = record.ts_truthy === true;
    let cluster = clusters.get(signatureIndex);
    if (cluster === undefined) {
      cluster = {
        signatureIndex,
        signatureRank:
          typeof record.signature_rank === "number"
            ? record.signature_rank
            : 0,
        count: 0,
        levels: new Map<string, number>(),
        firstTsIndex: i,
        firstTsTruthy: tsTruthy,
        lastTsIndex: i,
      };
      clusters.set(signatureIndex, cluster);
    }
    cluster.count += 1;
    cluster.levels.set(level, (cluster.levels.get(level) ?? 0) + 1);
    if (tsTruthy) {
      cluster.lastTsIndex = i;
      if (!cluster.firstTsTruthy) {
        cluster.firstTsIndex = i;
        cluster.firstTsTruthy = true;
      }
    }
  }
  const ordered = [...clusters.values()].sort(
    (a, b) =>
      b.count - a.count || a.signatureRank - b.signatureRank,
  );
  const errors =
    (levels.get("ERROR") ?? 0) +
    (levels.get("CRITICAL") ?? 0) +
    (levels.get("FATAL") ?? 0);
  return {
    state: "ok",
    total,
    levels: [...levels.entries()],
    error_count: errors,
    error_rate: total ? errors / total : 0.0,
    clusters: ordered.slice(0, MAX_CLUSTERS).map((cluster) => ({
      signature_index: cluster.signatureIndex,
      count: cluster.count,
      levels: [...cluster.levels.entries()],
      first_ts_index: cluster.firstTsIndex,
      last_ts_index: cluster.lastTsIndex,
    })),
    cluster_total: clusters.size,
    dropped_cross_space: droppedCrossSpace,
    capped: rawCount(params) > MAX_LINES,
  };
}

export interface LogClusterRequest {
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

export function dispatchLogCluster(
  request: LogClusterRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.log_cluster_space_id);
  switch (request.method) {
    case "plan":
      return planVerdict(params);
    case "analyze":
      return analyzeVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown log cluster method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as LogClusterRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchLogCluster(request),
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
