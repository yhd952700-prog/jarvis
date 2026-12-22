// Code graph judgement core: the deterministic
// verdict behind the Graphify code knowledge
// graph surface (src/ai/code_graph.py status /
// explain / callers / build gates, gateway
// code-graph endpoints) -- space non-empty gate,
// built/available/count inclusion for status,
// not-built load gate, concept non-empty gate,
// node dedupe by id (last node wins, first
// position kept), label/id substring match
// selection, link source/target selection,
// callers calls-relation + target filter, and
// the build preflight order (root directory ->
// graphify installed -> space) with the
// success / fallback / failure outcome. This
// core stores nothing and reads nothing --
// Python keeps concept / node label and id /
// link / root / path text and passes typed
// facts only (truthiness / conversion / lookup /
// hash / contains / membership / relation
// equality probe outcomes, id equality codes,
// counts, file-existence and process outcome
// facts); original text never crosses IPC and
// is refilled locally. Code graph queries are a
// cold path (one user-triggered status / explain
// / callers / build call, not the approval
// decision / RBAC / credential surface; Space
// membership is judged by the gateway guard
// before this surface); a core outage fails
// closed and no graph verdict is fabricated.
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
// compliance/DUAL-ENGINE-SBOM.json. Upstream source
// was not checked out or copied.
//
// JARVIS adaptations, registered not hidden
// (carried over from the deleted Python judgement
// in src/ai/code_graph.py): the rules are
// JARVIS's own judgement, moved here verbatim so
// code graph judgement has ONE authority; the
// Python copy is deleted. Quirks preserved: load
// (space gate -> not-built gate -> read) is judged
// before the concept gate; duplicate node ids
// collapse to the last node at the first position;
// label match short-circuits the id match; link
// source membership short-circuits target; callers
// target membership short-circuits the relation
// check; build preflight judges root, then the
// graphify executable, then space; a failed build
// with a fallback graph still succeeds by moving
// it. Narrowing registered: the Graphify CLI
// build (mature delegation) and subprocess, the
// graph.json read and JSON parse, the Space
// directory hash, meta persistence, and the
// fallback move stay Python data plane; only
// code graph judgement moved.
//
// Space guard layer + JSON dispatch are the JARVIS
// seam: judgement travels under the call's own
// Space envelope (empty space under global_legacy
// so this core judges the rejection); a payload
// claiming a Space must claim the envelope Space.

import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

export class CodeGraphCoreError extends Error {
  reason: string;
  params: Record<string, unknown>;

  constructor(
    reason: string,
    message: string,
    params: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "CodeGraphCoreError";
    this.reason = reason;
    this.params = params;
  }
}

function fail(
  reason: string,
  message: string,
  params: Record<string, unknown> = {},
): never {
  throw new CodeGraphCoreError(reason, message, params);
}

type Obj = Record<string, unknown>;

function asObj(value: unknown): Obj {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Obj)
    : {};
}

function errOr(value: unknown): string | null {
  return typeof value === "string" && value ? value : null;
}

function verdict(
  error: string | null,
  code: string | null,
  extra: Record<string, unknown> = {},
): Record<string, unknown> {
  return { error, code, ...extra };
}

function rowsOf(params: Obj): Obj[] {
  return Array.isArray(params.rows)
    ? (params.rows as unknown[]).map(asObj)
    : [];
}

function spaceGateOp(params: Obj): Record<string, unknown> {
  const error = errOr(params.space_error);
  if (error) return verdict(error, null);
  if (params.space_nonempty !== true) {
    return verdict(null, "space_required");
  }
  return verdict(null, null);
}

function loadGateOp(params: Obj): Record<string, unknown> {
  const fileError = errOr(params.is_file_error);
  if (fileError) return verdict(fileError, null);
  if (params.is_file !== true) {
    return verdict(null, "not_built");
  }
  const readError = errOr(params.read_error);
  if (readError) return verdict(readError, null);
  return verdict(null, null);
}

function conceptGateOp(params: Obj): Record<string, unknown> {
  const error = errOr(params.concept_error);
  if (error) return verdict(error, null);
  if (params.concept_nonempty !== true) {
    return verdict(null, "concept_required");
  }
  return verdict(null, null);
}

function nodesDedupeOp(params: Obj): Record<string, unknown> {
  const order: number[] = [];
  const winner = new Map<unknown, number>();
  for (const row of rowsOf(params)) {
    const error = errOr(row.error);
    if (error) return verdict(error, null);
    const index = typeof row.index === "number" ? row.index : 0;
    if (!winner.has(row.id_code)) order.push(row.id_code as number);
    winner.set(row.id_code, index);
  }
  const nodesError = errOr(params.nodes_error);
  if (nodesError) return verdict(nodesError, null);
  return verdict(null, null, {
    indices: order.map((code) => winner.get(code)),
  });
}

function selectOp(
  params: Obj,
  headErrorKeys: string[],
  keep: (row: Obj) => boolean,
): Record<string, unknown> {
  for (const key of headErrorKeys) {
    const error = errOr(params[key]);
    if (error) return verdict(error, null);
  }
  const indices: number[] = [];
  for (const row of rowsOf(params)) {
    const error = errOr(row.error);
    if (error) return verdict(error, null);
    if (keep(row)) {
      indices.push(typeof row.index === "number" ? row.index : 0);
    }
  }
  const tailError = errOr(params.tail_error);
  if (tailError) return verdict(tailError, null);
  return verdict(null, null, { indices });
}

function statusFinalizeOp(params: Obj): Record<string, unknown> {
  const availableError = errOr(params.available_error);
  if (availableError) return verdict(availableError, null);
  const builtError = errOr(params.built_error);
  if (builtError) return verdict(builtError, null);
  if (params.built !== true) {
    return verdict(null, null, { include_counts: false });
  }
  const fileError = errOr(params.is_file_error);
  if (fileError) return verdict(fileError, null);
  if (params.is_file !== true) {
    return verdict(null, "not_built");
  }
  const readError = errOr(params.read_error);
  if (readError) return verdict(readError, null);
  const nodesError = errOr(params.nodes_error);
  if (nodesError) return verdict(nodesError, null);
  const linksError = errOr(params.links_error);
  if (linksError) return verdict(linksError, null);
  return verdict(null, null, {
    include_counts: true,
    nodes: params.nodes_len,
    links: params.links_len,
  });
}

function buildPreflightOp(params: Obj): Record<string, unknown> {
  const rootError = errOr(params.root_error);
  if (rootError) return verdict(rootError, null);
  if (params.root_is_dir !== true) {
    return verdict(null, "root_not_dir");
  }
  const exeError = errOr(params.exe_error);
  if (exeError) return verdict(exeError, null);
  if (params.exe_present !== true) {
    return verdict(null, "not_installed");
  }
  const spaceError = errOr(params.space_error);
  if (spaceError) return verdict(spaceError, null);
  if (params.space_nonempty !== true) {
    return verdict(null, "space_required");
  }
  return verdict(null, null);
}

function buildOutcomeOp(params: Obj): Record<string, unknown> {
  const rcError = errOr(params.returncode_error);
  if (rcError) return verdict(rcError, null);
  const fileError = errOr(params.graph_file_error);
  if (fileError) return verdict(fileError, null);
  if (params.returncode_zero === true
      && params.graph_is_file === true) {
    return verdict(null, null, { outcome: "success" });
  }
  const fallbackError = errOr(params.fallback_error);
  if (fallbackError) return verdict(fallbackError, null);
  if (params.fallback_is_file === true) {
    return verdict(null, null, { outcome: "fallback" });
  }
  return verdict(null, null, { outcome: "fail" });
}

// --- dispatch -------------------------------------------------------

export interface CodeGraphRequest {
  space_id: string;
  method: string;
  params: Record<string, unknown>;
}

function guardSpace(envelopeSpace: string, claimed: unknown): void {
  if (claimed === undefined || claimed === null || claimed === "") return;
  if (String(claimed).trim() !== envelopeSpace) {
    fail("space_mismatch", "payload space does not match envelope space");
  }
}

export function dispatchCodeGraph(
  request: CodeGraphRequest,
): Record<string, unknown> {
  const envelopeSpace =
    typeof request.space_id === "string" ? request.space_id.trim() : "";
  if (!envelopeSpace) fail("space_missing", "space_id is required");
  const params = asObj(request.params);
  guardSpace(envelopeSpace, params.space_id);
  guardSpace(envelopeSpace, params.code_graph_space_id);
  switch (request.method) {
    case "space_gate":
      return spaceGateOp(params);
    case "load_gate":
      return loadGateOp(params);
    case "concept_gate":
      return conceptGateOp(params);
    case "nodes_dedupe":
      return nodesDedupeOp(params);
    case "match_select":
      return selectOp(params, [], (row) =>
        row.label_match === true || row.id_match === true);
    case "link_select":
      return selectOp(params, ["ids_error", "links_head_error"], (row) =>
        row.source_in === true || row.target_in === true);
    case "callers_filter":
      return selectOp(params, ["ids_error"], (row) =>
        row.target_in === true && row.relation_calls === true);
    case "status_finalize":
      return statusFinalizeOp(params);
    case "build_preflight":
      return buildPreflightOp(params);
    case "build_outcome":
      return buildOutcomeOp(params);
    default:
      return fail(
        "unknown_method",
        `unknown code graph method: ${String(request.method)}`,
      );
  }
}

const invokedPath = process.argv[1];
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    const request = JSON.parse(
      readFileSync(0, "utf8"),
    ) as CodeGraphRequest;
    process.stdout.write(
      JSON.stringify({
        ok: true,
        result: dispatchCodeGraph(request),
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
