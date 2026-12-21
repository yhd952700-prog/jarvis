// Benchmark judgement core: the CLI benchmark judgement
// (list type/status filtering, started_at descending
// stable order and Python pagination slicing; compare
// missing-run order, empty-set error, best score /
// fastest duration / winner with ties keeping the
// first; report type filtering with average and
// per-type count/average over all five types; baseline
// presence) as deterministic verdicts. This core stores
// nothing and reads nothing -- Python keeps the run
// registry, baseline mutation, timestamps and all
// rendering as single truth and passes typed facts
// only: type/status enum strings, score/duration
// numbers (inf/nan as special markers), started_at as
// a code-point sequence, presence booleans and indices.
// Run ids, names, metrics, descriptions, user text and
// credentials never cross IPC (runs return as indices
// into the caller's own list).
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
// src/cli/benchmark_commands.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// benchmark classification has ONE authority; the
// Python copy is deleted. Quirks preserved: a falsy
// type/status filter filters nothing, a truthy
// non-string filter matches nothing; list order is
// started_at descending with equal keys keeping
// registry order and a missing started_at sorting as
// the empty string; pagination keeps Python slice
// semantics for negative limit/offset; compare
// reports the first missing slot, an empty compare is
// an error, best/fastest/winner use Python max/min
// iteration so a leading nan score stays best and
// winner; report averages are 0 (int) for an empty
// set and per-type rows exist for all five types even
// under a type filter (filtered-out types count 0).
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// benchmark judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space. Sidecar unavailable fails closed
// in Python: the call raises, no benchmark verdict is
// fabricated.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class BenchmarkJudgementCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "BenchmarkJudgementCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new BenchmarkJudgementCoreError(reason, message, params);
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

// Python float fact: a JSON number, or {special} for inf/-inf/nan.
function numFact(value: unknown): number {
  if (typeof value === "number") return value;
  const special = asObj(value).special;
  if (special === "inf") return Infinity;
  if (special === "-inf") return -Infinity;
  if (special === "nan") return NaN;
  return 0;
}

function numOut(value: number): unknown {
  if (Number.isNaN(value)) return { special: "nan" };
  if (value === Infinity) return { special: "inf" };
  if (value === -Infinity) return { special: "-inf" };
  return value;
}

function filterMatch(
  truthy: unknown,
  filter: unknown,
  value: unknown,
): boolean {
  if (truthy !== true) return true;
  return typeof filter === "string" && value === filter;
}

function compareCodePoints(a: unknown, b: unknown): number {
  const left = asList(a);
  const right = asList(b);
  const shared = Math.min(left.length, right.length);
  for (let i = 0; i < shared; i += 1) {
    const x = typeof left[i] === "number" ? (left[i] as number) : 0;
    const y = typeof right[i] === "number" ? (right[i] as number) : 0;
    if (x !== y) return x < y ? -1 : 1;
  }
  if (left.length === right.length) return 0;
  return left.length < right.length ? -1 : 1;
}

// Python seq[start:stop] index window for a list of length n.
function sliceIndices(n: number, start: number, stop: number): number[] {
  const norm = (v: number) => (v < 0 ? Math.max(n + v, 0) : Math.min(v, n));
  const from = norm(start);
  const to = norm(stop);
  const out: number[] = [];
  for (let i = from; i < to; i += 1) out.push(i);
  return out;
}

function listVerdict(params: Obj): Obj {
  const runs = asList(params.runs).map(asObj);
  const kept = runs
    .map((run, index) => ({ run, index }))
    .filter(({ run }) =>
      filterMatch(params.type_filter_truthy, params.type_filter, run.type) &&
      filterMatch(
        params.status_filter_truthy, params.status_filter, run.status))
    .sort((a, b) => {
      const byStarted = compareCodePoints(b.run.started, a.run.started);
      return byStarted !== 0 ? byStarted : a.index - b.index;
    });
  const limit = typeof params.limit === "number" ? params.limit : 0;
  const offset = typeof params.offset === "number" ? params.offset : 0;
  const window = sliceIndices(kept.length, offset, offset + limit);
  return {
    total: kept.length,
    indices: window.map((i) => kept[i].index),
  };
}

function compareVerdict(params: Obj): Obj {
  const slots = asList(params.slots).map(asObj);
  const missing = slots.findIndex((slot) => slot.present !== true);
  if (missing >= 0) return { error: "not_found", missing_index: missing };
  if (slots.length === 0) return { error: "empty" };
  // Python max/min iteration: replace only on a strict
  // comparison, so nan never replaces and is never replaced.
  let best = numFact(slots[0].score);
  let fastest = numFact(slots[0].duration);
  let winner = 0;
  slots.forEach((slot, index) => {
    const score = numFact(slot.score);
    const duration = numFact(slot.duration);
    if (score > best) best = score;
    if (duration < fastest) fastest = duration;
    if (score > numFact(slots[winner].score)) winner = index;
  });
  return {
    best_score: numOut(best),
    fastest_ms: numOut(fastest),
    winner_index: winner,
  };
}

// CPython built-in sum() over floats: Neumaier compensated
// summation, so huge cancellations round like Python.
function pyFloatSum(values: number[]): number {
  let sum = 0;
  let compensation = 0;
  for (const x of values) {
    const t = sum + x;
    if (Math.abs(sum) >= Math.abs(x)) {
      compensation += (sum - t) + x;
    } else {
      compensation += (x - t) + sum;
    }
    sum = t;
  }
  if (compensation !== 0 && Number.isFinite(compensation)) {
    return sum + compensation;
  }
  return sum;
}

const BENCHMARK_TYPES = [
  "performance",
  "quality",
  "cost",
  "integration",
  "stress",
];

function reportVerdict(params: Obj): Obj {
  const runs = asList(params.runs).map(asObj)
    .filter((run) =>
      filterMatch(params.type_filter_truthy, params.type_filter, run.type));
  const avg = (rows: Obj[]): unknown =>
    rows.length === 0
      ? { special: "int-zero" }
      : numOut(pyFloatSum(rows.map((run) => numFact(run.score))) / rows.length);
  const byType: Obj = {};
  for (const type of BENCHMARK_TYPES) {
    const rows = runs.filter((run) => run.type === type);
    byType[type] = { count: rows.length, avg_score: avg(rows) };
  }
  return {
    total_runs: runs.length,
    avg_score: avg(runs),
    by_type: byType,
  };
}

function baselineVerdict(params: Obj): Obj {
  return { present: params.present === true };
}

export interface BenchmarkJudgementRequest {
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

export function dispatchBenchmarkJudgement(
  request: BenchmarkJudgementRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.benchmark_judgement_space_id);
  switch (request.method) {
    case "list":
      return listVerdict(params);
    case "compare":
      return compareVerdict(params);
    case "report":
      return reportVerdict(params);
    case "baseline":
      return baselineVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown benchmark judgement method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as BenchmarkJudgementRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchBenchmarkJudgement(request),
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
