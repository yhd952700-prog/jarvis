// Memory sleep core: the near-duplicate clustering
// judgement (threshold type/range fail-closed, empty
// texts never participate, cosine at or above the
// threshold unions, clusters of two or more with
// ascending indices in first-seen group order) as a
// deterministic unit plan. This core stores nothing
// and reads nothing -- Python keeps the memory texts
// and consolidation writes as single truth and passes
// typed facts only: the threshold kind/value, per-text
// token presence, and pairwise cosine outcomes from
// the numpy authority. Memory text and tokens never
// cross IPC.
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
// src/kernels/memory/sleep.py duplicate_clusters): the
// rules are JARVIS's own judgement, moved here verbatim
// so near-duplicate clustering has ONE authority; the
// Python copy is deleted. Tokenisation stays with the
// regex authority and cosine with the numpy authority
// in Python fact extraction; only the clustering
// decision moved. Quirks preserved: bool threshold is
// a type refusal (not 1), NaN/inf/out-of-(0,1] is a
// range refusal, threshold validation surfaces before
// any tokenisation (two-phase call), empty-token texts
// are skipped in pairing and grouping, union attaches
// the larger root under the smaller, and singleton
// groups are dropped. Sidecar unavailable fails closed
// in Python: consolidation refuses instead of
// fabricating clusters.
//
// Space guard layer + JSON dispatch are the JARVIS seam:
// clustering judgement is process-global judgement over
// already-read facts, so calls travel under the
// global_legacy envelope bucket; the signed envelope
// Space must match the params Space (enforced in
// server.ts), and a payload claiming a Space must claim
// the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class MemorySleepCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "MemorySleepCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new MemorySleepCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function parseThreshold(text: string): number {
  if (text === "inf") return Infinity;
  if (text === "-inf") return -Infinity;
  if (text === "nan") return NaN;
  return Number(text);
}

function validateVerdict(p: Obj): Record<string, unknown> {
  const kind = typeof p.threshold_kind === "string" ? p.threshold_kind : "other";
  const text = typeof p.threshold_text === "string" ? p.threshold_text : "";
  // Deleted Python: bool or non-(int|float) is a type
  // refusal; the adapter classifies by isinstance, so
  // subclasses of float arrive as "float" and bool is
  // its own kind.
  if (kind !== "int" && kind !== "float") {
    return { error: "threshold_type" };
  }
  const threshold = parseThreshold(text);
  if (!(threshold > 0.0 && threshold <= 1.0)) {
    return { error: "threshold_range" };
  }
  return {};
}

function clustersVerdict(p: Obj): Record<string, unknown> {
  const present = Array.isArray(p.present)
    ? p.present.map((v) => v === true)
    : [];
  const sims = Array.isArray(p.sims)
    ? p.sims.map((v) => (typeof v === "number" ? v : 0))
    : [];
  const threshold = parseThreshold(
    typeof p.threshold_text === "string" ? p.threshold_text : "",
  );
  const n = present.length;
  const parent = Array.from({ length: n }, (_, i) => i);
  const find = (start: number): number => {
    let i = start;
    while (parent[i] !== i) {
      parent[i] = parent[parent[i]];
      i = parent[i];
    }
    return i;
  };
  // Pairwise outcomes arrive in deleted evaluation
  // order: i ascending, j > i, present pairs only.
  let cursor = 0;
  for (let i = 0; i < n; i++) {
    if (!present[i]) continue;
    for (let j = i + 1; j < n; j++) {
      if (!present[j]) continue;
      const sim = cursor < sims.length ? sims[cursor] : 0;
      cursor += 1;
      if (sim >= threshold) {
        const ri = find(i);
        const rj = find(j);
        if (ri !== rj) parent[Math.max(ri, rj)] = Math.min(ri, rj);
      }
    }
  }
  const groups = new Map<number, number[]>();
  for (let i = 0; i < n; i++) {
    if (!present[i]) continue;
    const root = find(i);
    const group = groups.get(root);
    if (group) group.push(i);
    else groups.set(root, [i]);
  }
  const clusters = [...groups.values()]
    .filter((g) => g.length >= 2)
    .map((g) => [...g].sort((a, b) => a - b));
  return { clusters };
}

export interface MemorySleepRequest {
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

export function dispatchMemorySleep(
  request: MemorySleepRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.memory_sleep_space_id);
  switch (request.method) {
    case "validate":
      return validateVerdict(params);
    case "clusters":
      return clustersVerdict(params);
    default:
      return fail(
        "unknown_method",
        `unknown memory sleep method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as MemorySleepRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchMemorySleep(request),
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
