// Backup path rewrite judgement core: the
// deterministic verdicts behind the JSON path
// rewriting of src/backup/path_rewrite.py --
// old/new root empty gates after separator
// stripping, raw empty gate, JSON parse-failure
// no-change, recursive dict-value/list/string
// traversal, string prefix match (exact or
// slash-normalized case-insensitive) with the
// boundary requirement (equal length or a
// separator next) and rewrite counting, the
// sqlite column root gate, non-string row skip
// and the three-probe row attempt gate. The
// former Python judgement is deleted; this core
// is the ONE authority. It stores nothing and
// reads nothing -- Python probes staged in the
// old order, extracting typed facts only: text
// lengths, JSON parse outcome, node kinds,
// prefix equality booleans, boundary character
// class and probe-hit booleans. Path and JSON
// text never cross IPC and are refilled locally;
// sqlite/file IO and the JSON codec stay Python
// executor work. A core outage fails closed: no
// verdict is fabricated.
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
// Python str/rstrip/lower/JSON probes stay
// Python; only their typed facts enter IPC.
// Narrowing registered: bounded plain str roots
// and JSON text from sqlite TEXT columns.
// Quirks preserved: dict keys are never
// rewritten (values only); a sibling prefix
// without a separator boundary never matches;
// unchanged results keep the raw text verbatim
// (formatting preserved); rows whose raw text
// contains none of the three probes are never
// attempted, even if a normalized form would
// match after parsing.
//
// Space guard layer + JSON dispatch are the
// JARVIS seam: path rewrites are not bound to a
// Space, so calls travel under the
// global_legacy envelope; a payload claiming a
// Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class PathRewriteCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;
  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "PathRewriteCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new PathRewriteCoreError(reason, message, params);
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

function boolFact(
  fact: Record<string, unknown>, key: string,
): boolean {
  const value = fact[key];
  if (typeof value !== "boolean") {
    return fail(
      "bad_facts", `path rewrite fact ${key} is not boolean`);
  }
  return value;
}

function intFact(
  fact: Record<string, unknown>, key: string,
): number {
  const value = fact[key];
  if (typeof value !== "number" || !Number.isInteger(value)
      || value < 0) {
    return fail(
      "bad_facts", `path rewrite fact ${key} is not a count`);
  }
  return value;
}

function boolArr(value: unknown, key: string): boolean[] {
  return asArr(value).map((item) => {
    if (typeof item !== "boolean") {
      return fail(
        "bad_facts", `path rewrite fact ${key} is not boolean`);
    }
    return item;
  });
}

interface WalkResult {
  count: number;
  tree: unknown;
}

function walk(node: unknown): WalkResult {
  if (!Array.isArray(node) || node.length === 0) {
    return fail("bad_facts", "path rewrite tree node is malformed");
  }
  const kind = node[0];
  if (kind === "s") {
    const prefixSame = node[1];
    const boundary = node[2];
    if (typeof prefixSame !== "boolean"
        || typeof boundary !== "boolean") {
      return fail(
        "bad_facts", "path rewrite string facts are not boolean");
    }
    const rewrite = prefixSame && boundary;
    return { count: rewrite ? 1 : 0, tree: rewrite };
  }
  if (kind === "l" || kind === "d") {
    const children = asArr(node[1]).map((child) => walk(child));
    return {
      count: children.reduce((sum, child) => sum + child.count, 0),
      tree: children.map((child) => child.tree),
    };
  }
  if (kind === "o") {
    return { count: 0, tree: false };
  }
  return fail(
    "bad_facts", `path rewrite tree kind is unknown: ${String(kind)}`);
}

function judgeRewriteText(
  params: Record<string, unknown>,
): Verdict {
  const oldLen = intFact(params, "old_len");
  const newLen = intFact(params, "new_len");
  const rawLen = intFact(params, "raw_len");
  const parseOk = boolFact(params, "parse_ok");
  const parseError = params.parse_error_kind;
  if (parseError !== "none" && parseError !== "value"
      && parseError !== "type") {
    return fail(
      "bad_facts", "path rewrite parse error kind is unknown");
  }
  if (oldLen === 0 || newLen === 0 || rawLen === 0) {
    return { action: "unchanged", count: 0 };
  }
  if (parseError === "type") {
    return { action: "raise", source: "parse_type" };
  }
  if (!parseOk) {
    return { action: "unchanged", count: 0 };
  }
  const result = walk(params.tree);
  if (result.count === 0) {
    return { action: "unchanged", count: 0 };
  }
  return { action: "rewrite", count: result.count, tree: result.tree };
}

function judgeColumnGate(
  params: Record<string, unknown>,
): Verdict {
  const oldLen = intFact(params, "old_len");
  const newLen = intFact(params, "new_len");
  return { proceed: oldLen > 0 && newLen > 0 };
}

function judgeRowsGate(
  params: Record<string, unknown>,
): Verdict {
  const isStr = boolArr(params.is_str, "is_str");
  const probeHits = asArr(params.probe_hits).map((row) =>
    boolArr(row, "probe_hits"));
  if (probeHits.length !== isStr.length
      || probeHits.some((row) => row.length !== 3)) {
    return fail("bad_facts", "path rewrite row facts incomplete");
  }
  return {
    attempt: isStr.map((str, index) =>
      str && probeHits[index].some((hit) => hit)),
  };
}

function judge(
  method: string, params: Record<string, unknown>,
): Verdict {
  if (method !== "path_rewrite") {
    return fail(
      "unknown_method", `unknown path rewrite method: ${method}`);
  }
  switch (params.phase) {
    case "rewrite_text": return judgeRewriteText(params);
    case "column_gate": return judgeColumnGate(params);
    case "rows_gate": return judgeRowsGate(params);
    default:
      return fail(
        "unknown_phase",
        `unknown path rewrite phase: ${String(params.phase)}`);
  }
}

export interface PathRewriteRequest {
  space_id?: unknown;
  method?: unknown;
  params?: unknown;
}

function guardSpace(envelope: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null) return;
  const value = typeof claimed === "string" ? claimed.trim() : "";
  if (value && value !== envelope) {
    fail(
      "space_mismatch",
      "payload space does not match envelope space");
  }
}

export function dispatchPathRewrite(
  request: PathRewriteRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string"
      ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.path_rewrite_space_id);
  return judge(String(request.method), params);
}

const invokedPath = process.argv[1];
if (invokedPath
    && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as PathRewriteRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchPathRewrite(request),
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
