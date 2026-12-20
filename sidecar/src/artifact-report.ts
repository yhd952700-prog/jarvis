// Artifact report judgement core: latest write observation per
// (workspace, path), workspace disk-usage aggregation (per
// directory, largest files, missing count), and cleanup
// suggestions (failed/cancelled execution leftovers, version
// pileup, duplicate content, stale records) with the final
// reclaimable-first sort. Suggestions only -- this core never
// deletes anything and holds no state; Python keeps the artifact
// index, filesystem verification, journal reading and all text
// assembly (titles/actions/evidence labels) as single truth and
// applies the verdict. Only encoded facts cross IPC: workspace /
// path / directory / execution / content-hash identities arrive
// as integer ids with Python-assigned string-sort ranks, plus
// versions, sizes, existence and status enums -- no file path,
// directory name, hash value, execution id or file content
// crosses IPC, and no credential crosses IPC.
//
// Upstream provenance: validator judgement form after Paperclip
// (MIT, commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77)
// packages/shared/src/validators/*. Directory-level licence:
// packages/shared/package.json declares "license": "MIT", covered
// by the repository root LICENSE (MIT); no upstream root NOTICE,
// and no enterprise/ee/AGPL/BSL/SSPL code in these paths. See
// sidecar/NOTICE.md and compliance/DUAL-ENGINE-SBOM.json.
//
// JARVIS adaptations, registered not hidden (carried over from
// the deleted Python judgement in src/artifacts/report.py):
// - The classification rules, thresholds and sort orders are
//   JARVIS's own judgement, moved here verbatim so artifact
//   report judgement has ONE authority; the Python copy is
//   deleted. Execution outcome classification (cancelled /
//   completed with failed count or non-success status = failed /
//   otherwise completed / no terminal event = unknown) is judged
//   here from encoded event facts.
// - Fact extraction in Python assigns ids and string-sort ranks
//   so exact Python string ordering survives the IPC boundary
//   without sending the strings. Non-integer top/min_versions
//   (a type-face the old Python only failed on incidentally)
//   are refused here as artifact_report_invalid.
// - Space guard layer + JSON dispatch are the JARVIS seam (Space
//   added last per Hughes ruling): the signed envelope Space must
//   match the params Space (enforced in server.ts), and a payload
//   claiming a Space must claim the envelope Space. The artifact
//   CLI is a local owner report with no Space of its own, so
//   calls travel under the global_legacy bucket, which grants
//   nothing. Sidecar unavailable fails closed in Python: the
//   report call raises -- no usage or suggestion list is
//   fabricated locally and no Python fallback decision path runs
//   when the core is down.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export const GLOBAL_SPACE = "global_legacy";

export class ArtifactReportCoreError extends Error {
  reason: string;

  constructor(reason: string, message: string) {
    super(message);
    this.name = "ArtifactReportCoreError";
    this.reason = reason;
  }
}

function fail(reason: string, message: string): never {
  throw new ArtifactReportCoreError(reason, message);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function invalid(message: string): never {
  return fail("artifact_report_invalid", message);
}

function intFact(value: unknown, label: string, min: number): number {
  if (
    typeof value !== "number" ||
    !Number.isInteger(value) ||
    value < min ||
    value > Number.MAX_SAFE_INTEGER
  ) {
    return invalid(`${label}须为不小于 ${min} 的整数`);
  }
  return value;
}

function idFact(value: unknown, label: string): number {
  return intFact(value, label, 0);
}

function optIdFact(value: unknown, label: string): number | null {
  if (value === null || value === undefined) return null;
  return idFact(value, label);
}

function boolFact(value: unknown, label: string): boolean {
  if (typeof value !== "boolean") return invalid(`${label}须为布尔值`);
  return value;
}

function listFact(value: unknown, label: string): Obj[] {
  if (!Array.isArray(value)) return invalid(`${label}须为列表`);
  return value.map((item) => asObj(item));
}

interface LatestRecord {
  ws: number;
  path: number;
  version: number;
}

function judgeLatest(params: Obj): Record<string, unknown> {
  const records = listFact(params.records, "records").map(
    (raw): LatestRecord => ({
      ws: idFact(raw.ws, "ws"),
      path: idFact(raw.path, "path"),
      version: intFact(raw.version, "version", 0),
    }),
  );
  const order: string[] = [];
  const best = new Map<string, number>();
  records.forEach((record, index) => {
    const key = `${record.ws}:${record.path}`;
    const current = best.get(key);
    if (current === undefined) {
      order.push(key);
      best.set(key, index);
    } else if (record.version > records[current].version) {
      best.set(key, index);
    }
  });
  return { indices: order.map((key) => best.get(key) as number) };
}

interface UsageState {
  index: number;
  dir: number;
  dirRank: number;
  pathRank: number;
  exists: boolean;
  size: number | null;
}

function judgeUsage(params: Obj): Record<string, unknown> {
  const indexRecords = intFact(params.index_records, "index_records", 0);
  const top = intFact(params.top, "top", -Number.MAX_SAFE_INTEGER);
  const latest = listFact(params.latest, "latest").map(
    (raw): UsageState => ({
      index: idFact(raw.index, "index"),
      dir: idFact(raw.dir, "dir"),
      dirRank: idFact(raw.dir_rank, "dir_rank"),
      pathRank: idFact(raw.path_rank, "path_rank"),
      exists: boolFact(raw.exists, "exists"),
      size:
        raw.size === null || raw.size === undefined
          ? null
          : intFact(raw.size, "size", 0),
    }),
  );
  const buckets = new Map<number, { dir: number; dirRank: number; files: number; bytes: number }>();
  const kept: UsageState[] = [];
  let missing = 0;
  for (const state of latest) {
    if (!state.exists) {
      missing += 1;
      continue;
    }
    let bucket = buckets.get(state.dir);
    if (!bucket) {
      bucket = { dir: state.dir, dirRank: state.dirRank, files: 0, bytes: 0 };
      buckets.set(state.dir, bucket);
    }
    bucket.files += 1;
    bucket.bytes += state.size ?? 0;
    kept.push(state);
  }
  const directories = [...buckets.values()]
    .sort((a, b) => b.bytes - a.bytes || a.dirRank - b.dirRank)
    .map((bucket) => ({
      dir: bucket.dir,
      files: bucket.files,
      bytes: bucket.bytes,
    }));
  const largest = kept
    .slice()
    .sort(
      (a, b) =>
        (b.size ?? 0) - (a.size ?? 0) || a.pathRank - b.pathRank,
    )
    .slice(0, Math.max(top, 0))
    .map((state) => state.index);
  return {
    total_files: kept.length,
    total_bytes: kept.reduce((sum, state) => sum + (state.size ?? 0), 0),
    index_records: indexRecords,
    missing_records: missing,
    directories,
    largest_indices: largest,
  };
}

const STATUSES = new Set([
  "present_unchanged",
  "present_changed",
  "missing",
  "unverifiable",
]);

interface CleanupRecord {
  path: number;
  pathRank: number;
  version: number;
  execution: number | null;
  executionRank: number | null;
  hash: number | null;
  hashRank: number | null;
}

interface CleanupState {
  index: number;
  path: number;
  pathRank: number;
  version: number;
  execution: number | null;
  exists: boolean;
  size: number | null;
  status: string;
}

interface Suggestion {
  kind: string;
  record_indices: number[];
  reclaimable_bytes: number;
  first_path_rank: number;
  [key: string]: unknown;
}

function judgeOutcome(events: Obj[]): string | null {
  let outcome: string | null = null;
  for (const event of events) {
    const kind = event.kind;
    if (kind === "cancelled") {
      outcome = "cancelled";
    } else if (kind === "completed") {
      const failedPositive = boolFact(
        event.failed_positive,
        "failed_positive",
      );
      const statusKind = event.status_kind;
      if (
        statusKind !== "completed" &&
        statusKind !== "success" &&
        statusKind !== "other" &&
        statusKind !== "none"
      ) {
        return invalid("status_kind 非法");
      }
      outcome =
        failedPositive || statusKind === "other" ? "failed" : "completed";
    } else if (kind !== "other") {
      return invalid("event kind 非法");
    }
  }
  return outcome;
}

function judgeCleanup(params: Obj): Record<string, unknown> {
  const minVersions = intFact(
    params.min_versions,
    "min_versions",
    -Number.MAX_SAFE_INTEGER,
  );
  const journal = boolFact(params.journal, "journal");
  const records = listFact(params.records, "records").map(
    (raw): CleanupRecord => ({
      path: idFact(raw.path, "path"),
      pathRank: idFact(raw.path_rank, "path_rank"),
      version: intFact(raw.version, "version", 0),
      execution: optIdFact(raw.execution, "execution"),
      executionRank: optIdFact(raw.execution_rank, "execution_rank"),
      hash: optIdFact(raw.hash, "hash"),
      hashRank: optIdFact(raw.hash_rank, "hash_rank"),
    }),
  );
  const latest = listFact(params.latest, "latest").map(
    (raw): CleanupState => {
      const status = raw.status;
      if (typeof status !== "string" || !STATUSES.has(status)) {
        return invalid("status 非法");
      }
      return {
        index: idFact(raw.index, "index"),
        path: idFact(raw.path, "path"),
        pathRank: idFact(raw.path_rank, "path_rank"),
        version: intFact(raw.version, "version", 0),
        execution: optIdFact(raw.execution, "execution"),
        exists: boolFact(raw.exists, "exists"),
        size:
          raw.size === null || raw.size === undefined
            ? null
            : intFact(raw.size, "size", 0),
        status,
      };
    },
  );
  const stateByIndex = new Map(latest.map((state) => [state.index, state]));
  const suggestions: Suggestion[] = [];

  // 1) Failed/cancelled execution leftovers (journal required).
  if (journal) {
    const outcomes = new Map<number, string | null>();
    for (const raw of listFact(params.executions, "executions")) {
      const execution = idFact(raw.execution, "execution");
      outcomes.set(execution, judgeOutcome(listFact(raw.events, "events")));
    }
    const byExecution = new Map<
      number,
      { rank: number; states: CleanupState[] }
    >();
    for (const state of latest) {
      if (state.execution === null || !state.exists) continue;
      const record = records[state.index];
      const rank = record?.executionRank ?? state.execution;
      let group = byExecution.get(state.execution);
      if (!group) {
        group = { rank, states: [] };
        byExecution.set(state.execution, group);
      }
      group.states.push(state);
    }
    const groups = [...byExecution.entries()].sort(
      (a, b) => a[1].rank - b[1].rank,
    );
    for (const [execution, group] of groups) {
      const outcome = outcomes.get(execution) ?? null;
      if (outcome !== "failed" && outcome !== "cancelled") continue;
      const dedup = new Map<number, CleanupState>();
      for (const state of group.states) {
        const current = dedup.get(state.path);
        if (!current || state.version >= current.version) {
          dedup.set(state.path, state);
        }
      }
      const kept = [...dedup.values()].sort(
        (a, b) => a.pathRank - b.pathRank,
      );
      suggestions.push({
        kind: "failed_execution",
        record_indices: kept.map((state) => state.index),
        reclaimable_bytes: kept.reduce(
          (sum, state) => sum + (state.size ?? 0),
          0,
        ),
        first_path_rank: kept[0]?.pathRank ?? 0,
        execution,
        outcome,
        files: kept.length,
      });
    }
  }

  // 2) Version pileup per path (index rows, no disk reclaim).
  const versionsByPath = new Map<
    number,
    { pathRank: number; rows: Array<{ record: CleanupRecord; index: number }> }
  >();
  records.forEach((record, index) => {
    let group = versionsByPath.get(record.path);
    if (!group) {
      group = { pathRank: record.pathRank, rows: [] };
      versionsByPath.set(record.path, group);
    }
    group.rows.push({ record, index });
  });
  const pileups = [...versionsByPath.entries()].sort(
    (a, b) => a[1].pathRank - b[1].pathRank,
  );
  for (const [path, group] of pileups) {
    if (group.rows.length < Math.max(minVersions, 2)) continue;
    let latestRow = group.rows[0];
    for (const row of group.rows) {
      if (row.record.version > latestRow.record.version) latestRow = row;
    }
    const state = stateByIndex.get(latestRow.index);
    suggestions.push({
      kind: "version_pileup",
      record_indices: [latestRow.index],
      reclaimable_bytes: 0,
      first_path_rank: group.pathRank,
      path,
      versions: group.rows.length,
      latest_version: latestRow.record.version,
      latest_status: state ? state.status : "unknown",
      latest_size: state ? state.size : null,
    });
  }

  // 3) Duplicate content across paths (only real disk reclaim).
  const byHash = new Map<
    number,
    { hashRank: number; states: CleanupState[] }
  >();
  for (const state of latest) {
    if (!state.exists || !state.size) continue;
    if (state.status !== "present_unchanged") continue;
    const record = records[state.index];
    if (!record || record.hash === null) continue;
    let group = byHash.get(record.hash);
    if (!group) {
      group = { hashRank: record.hashRank ?? record.hash, states: [] };
      byHash.set(record.hash, group);
    }
    group.states.push(state);
  }
  const dupGroups = [...byHash.entries()].sort(
    (a, b) => a[1].hashRank - b[1].hashRank,
  );
  for (const [hash, group] of dupGroups) {
    if (group.states.length < 2) continue;
    const sorted = group.states
      .slice()
      .sort((a, b) => a.pathRank - b.pathRank);
    const keep = sorted[0];
    const others = sorted.slice(1);
    suggestions.push({
      kind: "duplicate_content",
      record_indices: sorted.map((state) => state.index),
      reclaimable_bytes: others.reduce(
        (sum, state) => sum + (state.size ?? 0),
        0,
      ),
      first_path_rank: keep.pathRank,
      hash,
      files: sorted.length,
      size_each: keep.size,
      keep_index: keep.index,
    });
  }

  // 4) Stale records whose file is gone (index rows only).
  const stale = latest
    .filter((state) => !state.exists)
    .sort((a, b) => a.pathRank - b.pathRank);
  if (stale.length > 0) {
    suggestions.push({
      kind: "stale_record",
      record_indices: stale.map((state) => state.index),
      reclaimable_bytes: 0,
      first_path_rank: stale[0].pathRank,
      records: stale.length,
      statuses: [...new Set(stale.map((state) => state.status))].sort(),
    });
  }

  suggestions.sort(
    (a, b) =>
      b.reclaimable_bytes - a.reclaimable_bytes ||
      (a.kind < b.kind ? -1 : a.kind > b.kind ? 1 : 0) ||
      a.first_path_rank - b.first_path_rank,
  );
  return {
    suggestions: suggestions.map(({ first_path_rank, ...rest }) => rest),
  };
}

export interface ArtifactReportRequest {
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

export function dispatchArtifactReport(
  request: ArtifactReportRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.artifact_space_id);
  switch (request.method) {
    case "latest":
      return judgeLatest(params);
    case "usage":
      return judgeUsage(params);
    case "cleanup":
      return judgeCleanup(params);
    default:
      return fail(
        "unknown_method",
        `unknown artifact report method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as ArtifactReportRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchArtifactReport(request),
      }),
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
